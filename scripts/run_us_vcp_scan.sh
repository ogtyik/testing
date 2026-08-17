#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
OUT_DIR="${HERMES_VCP_OUT_DIR:-$ROOT_DIR/output}"
PYTHON_BIN="${HERMES_VCP_PYTHON:-python}"
mkdir -p "$OUT_DIR"

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
ARTIFACT_DIR="$OUT_DIR/$STAMP"
STDERR_PATH="$ARTIFACT_DIR/us_vcp_scan_stderr.log"
mkdir -p "$ARTIFACT_DIR"

export OMP_NUM_THREADS="${OMP_NUM_THREADS:-1}"
export OPENBLAS_NUM_THREADS="${OPENBLAS_NUM_THREADS:-1}"
export MKL_NUM_THREADS="${MKL_NUM_THREADS:-1}"
export NUMEXPR_NUM_THREADS="${NUMEXPR_NUM_THREADS:-1}"

NASDAQ_LISTED_CACHE="$ROOT_DIR/data/universe/nasdaqlisted.txt"
OTHER_LISTED_CACHE="$ROOT_DIR/data/universe/otherlisted.txt"
UNIVERSE_CSV="$ROOT_DIR/data/universe/us_symbols.csv"
MONTHLY_EXCLUDED_JSON="$ROOT_DIR/data/universe/monthly_excluded_symbols.json"
MANUAL_EXCLUDE_PATH="$ROOT_DIR/config/exclude_symbols.txt"
if [[ ! -f "$NASDAQ_LISTED_CACHE" || ! -f "$OTHER_LISTED_CACHE" || ! -f "$UNIVERSE_CSV" || ! -f "$MONTHLY_EXCLUDED_JSON" ]]; then
  echo "Monthly liquidity universe missing; run scripts/update_symbol_universe.py first." >&2
  exit 1
fi

export ARTIFACT_DIR NASDAQ_LISTED_CACHE OTHER_LISTED_CACHE ROOT_DIR UNIVERSE_CSV MONTHLY_EXCLUDED_JSON MANUAL_EXCLUDE_PATH
"$PYTHON_BIN" - <<'PY'
import json
import os
from pathlib import Path
import sys

root = Path(os.environ['ROOT_DIR'])
sys.path.insert(0, str(root))
import pandas as pd

config_dir = root / 'config'
config_dir.mkdir(parents=True, exist_ok=True)
manual_path = Path(os.environ['MANUAL_EXCLUDE_PATH'])
if not manual_path.exists():
    manual_path.write_text('# One symbol per line, e.g. AAPL or BRK.B\n', encoding='utf-8')

artifact_dir = Path(os.environ['ARTIFACT_DIR'])
universe_csv = Path(os.environ['UNIVERSE_CSV'])
monthly_json = Path(os.environ['MONTHLY_EXCLUDED_JSON'])
base_df = pd.read_csv(universe_csv)
if 'Symbol' not in base_df.columns:
    raise SystemExit('us_symbols.csv missing Symbol column')
base_df['Symbol'] = base_df['Symbol'].astype(str).str.upper()
base_symbols = base_df['Symbol'].tolist()

payload = json.loads(monthly_json.read_text(encoding='utf-8'))
generated_symbols = {str(x).upper() for x in payload.get('generated_symbols', []) or []}

manual_symbols = set()
for raw in manual_path.read_text(encoding='utf-8').splitlines():
    line = raw.strip().upper()
    if not line or line.startswith('#'):
        continue
    manual_symbols.add(line)
    manual_symbols.add(line.replace('-', '.'))
    manual_symbols.add(line.replace('.', '-'))

filtered = [sym for sym in base_symbols if sym not in generated_symbols and sym not in manual_symbols]
(artifact_dir / 'all_symbols.txt').write_text('\n'.join(filtered) + ('\n' if filtered else ''), encoding='utf-8')
summary = {
    'base_pool_symbols': len(base_symbols),
    'generated_excluded_overlap': sum(1 for sym in base_symbols if sym in generated_symbols),
    'manual_excluded_applied': sum(1 for sym in base_symbols if sym in manual_symbols),
    'final_scan_symbols': len(filtered),
    'universe_csv': str(universe_csv),
    'generated_exclusions_json': str(monthly_json),
    'manual_exclude_path': str(manual_path),
}
(artifact_dir / 'prefilter_summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
# Write prefilter summary to stderr so it doesn't pollute stdout (markdown report)
import sys
print(json.dumps(summary, ensure_ascii=False), file=sys.stderr)
PY

DIRECT_MODE=0
for arg in "$@"; do
  if [[ "$arg" == "--max-symbols" ]]; then
    DIRECT_MODE=1
    break
  fi
done

if [[ "$DIRECT_MODE" == "1" ]]; then
  "$PYTHON_BIN" "$ROOT_DIR/us_vcp_scan.py" \
    --format markdown \
    --symbols-file "$ARTIFACT_DIR/all_symbols.txt" \
    --stderr-path "$STDERR_PATH" \
    --artifact-dir "$ARTIFACT_DIR" \
    --shards "${HERMES_VCP_SHARDS:-3}" \
    --stage1-period "${HERMES_VCP_STAGE1_PERIOD:-20d}" \
    --stage1-batch "${HERMES_VCP_STAGE1_BATCH:-120}" \
    --stage2-batch "${HERMES_VCP_STAGE2_BATCH:-100}" \
    "$@"
  exit 0
fi

UNIVERSE_SHARDS="${HERMES_VCP_UNIVERSE_SHARDS:-18}"
WORKER_CONCURRENCY="${HERMES_VCP_WORKER_CONCURRENCY:-6}"
PER_WORKER_STAGE2_SHARDS="${HERMES_VCP_STAGE2_SHARDS_PER_WORKER:-1}"
STAGE1_BATCH="${HERMES_VCP_STAGE1_BATCH:-120}"
STAGE2_BATCH="${HERMES_VCP_STAGE2_BATCH:-100}"
STAGE1_PERIOD="${HERMES_VCP_STAGE1_PERIOD:-20d}"
WORKER_STAGGER="${HERMES_VCP_WORKER_STAGGER:-0.5}"
export WORKER_CONCURRENCY PER_WORKER_STAGE2_SHARDS STAGE1_BATCH STAGE2_BATCH STAGE1_PERIOD WORKER_STAGGER

UNIVERSE_SHARDS="${HERMES_VCP_UNIVERSE_SHARDS:-18}"
WORKER_CONCURRENCY="${HERMES_VCP_WORKER_CONCURRENCY:-6}"
PER_WORKER_STAGE2_SHARDS="${HERMES_VCP_STAGE2_SHARDS_PER_WORKER:-1}"
STAGE1_BATCH="${HERMES_VCP_STAGE1_BATCH:-120}"
STAGE2_BATCH="${HERMES_VCP_STAGE2_BATCH:-100}"
STAGE1_PERIOD="${HERMES_VCP_STAGE1_PERIOD:-20d}"
WORKER_STAGGER="${HERMES_VCP_WORKER_STAGGER:-0.5}"
export WORKER_CONCURRENCY PER_WORKER_STAGE2_SHARDS STAGE1_BATCH STAGE2_BATCH STAGE1_PERIOD WORKER_STAGGER

WORKER_DIRS=()
ACTIVE_JOBS=0
FAILURES=0
export UNIVERSE_SHARDS
mapfile -t SHARD_SYMBOL_FILES < <("$PYTHON_BIN" - <<'PY'
import os
from pathlib import Path
import sys

root = Path(os.environ['ROOT_DIR'])
sys.path.insert(0, str(root))
import us_vcp_scan  # noqa: E402

artifact_dir = Path(os.environ['ARTIFACT_DIR'])
universe_shards = int(os.environ.get('UNIVERSE_SHARDS', '1'))
symbols = [line.strip() for line in (artifact_dir / 'all_symbols.txt').read_text(encoding='utf-8').splitlines() if line.strip()]
for idx, shard in enumerate(us_vcp_scan.split_into_shards(symbols, universe_shards), start=1):
    path = artifact_dir / f'symbols_{idx:02d}.txt'
    path.write_text('\n'.join(shard) + '\n', encoding='utf-8')
    print(path)
PY
)

ACTUAL_UNIVERSE_SHARDS=${#SHARD_SYMBOL_FILES[@]}
if (( ACTUAL_UNIVERSE_SHARDS == 0 )); then
  echo "No symbols remained after prefilter; nothing to scan." >&2
  exit 1
fi
export ACTUAL_UNIVERSE_SHARDS
for ((i=0; i<ACTUAL_UNIVERSE_SHARDS; i++)); do
  WORKER_DIR="$ARTIFACT_DIR/worker_$(printf '%02d' $((i+1)))"
  mkdir -p "$WORKER_DIR"
  WORKER_DIRS+=("$WORKER_DIR")
  SYMBOLS_FILE="${SHARD_SYMBOL_FILES[$i]}"
  (
    "$PYTHON_BIN" "$ROOT_DIR/us_vcp_scan.py" \
      --format json \
      --symbols-file "$SYMBOLS_FILE" \
      --stderr-path "$WORKER_DIR/us_vcp_scan_stderr.log" \
      --artifact-dir "$WORKER_DIR" \
      --worker-dir "$WORKER_DIR" \
      --shards "$PER_WORKER_STAGE2_SHARDS" \
      --stage1-period "$STAGE1_PERIOD" \
      --stage1-batch "$STAGE1_BATCH" \
      --stage2-batch "$STAGE2_BATCH" \
      > "$WORKER_DIR/result.json" 2> "$WORKER_DIR/raw_stderr.log"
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
export WORKER_DIRS_JOINED FAILURES ARTIFACT_DIR UNIVERSE_SHARDS
"$PYTHON_BIN" - <<'PY'
import json
import os
import sys
import pickle
from datetime import datetime, timezone
from pathlib import Path

root = Path(os.environ['ROOT_DIR'])
sys.path.insert(0, str(root))
import us_vcp_scan  # noqa: E402

worker_dirs = [Path(x) for x in os.environ['WORKER_DIRS_JOINED'].splitlines() if x.strip()]
failures = int(os.environ.get('FAILURES', '0'))
artifact_dir = Path(os.environ['ARTIFACT_DIR'])
requested_universe_shards = int(os.environ.get('UNIVERSE_SHARDS', '1'))
actual_universe_shards = int(os.environ.get('ACTUAL_UNIVERSE_SHARDS', '1'))

# Load results from all workers
results = []
shards = []
stage1_misses = 0
stage2_misses = 0
universe_total = 0
liquid_count = 0
deep_scan_count = 0
candidate_total = 0
all_liquid = []
miss2 = set()
shard_summaries = []
stderr_chunks = []

for worker_dir in worker_dirs:
    result_path = worker_dir / 'result.json'
    if not result_path.exists():
        continue
    try:
        payload = json.loads(result_path.read_text(encoding='utf-8'))
    except Exception:
        continue
    
    # Aggregate from result.json
    results.extend(payload.get('results', []) or [])
    shards.extend(payload.get('shards', []) or [])
    stage1_misses += int(payload.get('stage1_misses', 0) or 0)
    stage2_misses += int(payload.get('stage2_misses', 0) or 0)
    universe_total += int(payload.get('universe_total', 0) or 0)
    liquid_count += int(payload.get('liquid_count', 0) or 0)
    deep_scan_count += int(payload.get('deep_scan_count', 0) or 0)
    candidate_total += int(payload.get('candidate_total', 0) or 0)
    all_liquid.extend(payload.get('liquid_symbols') or [])
    miss2.update(payload.get('miss_symbols') or [])
    
    # Collect stderr
    stderr_path = worker_dir / 'us_vcp_scan_stderr.log'
    if stderr_path.exists():
        stderr_chunks.append(f"===== {worker_dir.name} =====\n" + stderr_path.read_text(encoding='utf-8'))
    
    # Collect shard summaries
    worker_name = worker_dir.name
    worker_num = int(worker_name.split('_')[-1]) if '_' in worker_name and worker_name.split('_')[-1].isdigit() else None
    for path in sorted(worker_dir.glob('shard_*.json')):
        shard_payload = json.loads(path.read_text(encoding='utf-8'))
        summary = dict(shard_payload.get('summary') or {})
        summary['worker'] = worker_num
        summary['worker_label'] = worker_name
        summary['local_shard'] = int(summary.get('shard') or 0)
        summary['shard'] = len(shard_summaries) + 1
        shard_summaries.append(summary)

# Deduplicate liquid symbols
unique_liquid = []
seen = set()
for sym in all_liquid:
    if sym and sym not in seen:
        seen.add(sym)
        unique_liquid.append(sym)

# Save combined stage1 summary
stage1_summary = {
    'generated_at_utc': datetime.now(timezone.utc).isoformat(),
    'universe_total': universe_total,
    'liquid_count': len(unique_liquid),
    'stage1_misses': stage1_misses,
    'liquid_symbols': unique_liquid,
    'universe_source': 'local_cache',
    'run_config': {
        'mode': 'single-cron full-market',
        'requested_universe_shards': int(os.environ.get('UNIVERSE_SHARDS', '0') or 0),
        'worker_concurrency': int(os.environ.get('WORKER_CONCURRENCY', '0') or 0),
        'stage1_period': os.environ.get('STAGE1_PERIOD', ''),
        'stage1_batch': int(os.environ.get('STAGE1_BATCH', '0') or 0),
        'stage2_batch': int(os.environ.get('STAGE2_BATCH', '0') or 0),
        'stage2_shards_per_worker': int(os.environ.get('PER_WORKER_STAGE2_SHARDS', '0') or 0),
        'worker_stagger_seconds': float(os.environ.get('WORKER_STAGGER', '0') or 0),
        'max_symbols': os.environ.get('MAX_SYMBOLS', '') or 'all',
    },
}
(artifact_dir / 'combined_stage1.json').write_text(json.dumps(stage1_summary, ensure_ascii=False, indent=2), encoding='utf-8')
(artifact_dir / 'combined_stderr_note.txt').write_text('\n\n'.join(stderr_chunks), encoding='utf-8')

# Sort results by score
results.sort(key=lambda x: (x['_sort_breakout_date'], x['_sort_pullback_date'], x['_sort_score']), reverse=True)

# ========== 新增：載入所有 stage2 pickle ==========
stage2_data = {}
for worker_dir in worker_dirs:
    for pkl_path in worker_dir.glob('shard_*_data.pkl'):
        with open(pkl_path, 'rb') as f:
            shard_data = pickle.load(f)
            stage2_data.update(shard_data)
# Also check artifact_dir for pickles (fallback)
for pkl_path in artifact_dir.glob('shard_*_data.pkl'):
    with open(pkl_path, 'rb') as f:
        shard_data = pickle.load(f)
        stage2_data.update(shard_data)
# ================================================

# ========== 新增：執行視覺分析（只針對前 20 檔） ==========
api_key = os.environ.get('NVIDIA_API_KEY')
if api_key and results:
    try:
        from nvidia_vision_analyzer import analyze_top20
        top_candidates = results[:20]
        updated_top = analyze_top20(
            top_candidates,
            stage2_data,
            artifact_dir,
            api_key,
            top_n=20,
            max_concurrent=3
        )
        updated_map = {item['symbol']: item for item in updated_top}
        for i, row in enumerate(results):
            if row['symbol'] in updated_map:
                results[i] = updated_map[row['symbol']]
        results.sort(key=lambda x: x.get('final_score', x['_sort_score']), reverse=True)
        print(f"Visual analysis completed for {len(updated_top)} candidates")
    except Exception as e:
        print(f"Visual analysis error: {e}")
# ====================================================

near_rows = sorted([row for row in results if row.get('stage') == '近突破點'], key=lambda x: (x['_sort_breakout_date'], x['_sort_pullback_date'], x['_sort_score']), reverse=True)
breakout_rows = sorted([row for row in results if row.get('stage') == '剛突破'], key=lambda x: (x['_sort_breakout_date'], x['_sort_pullback_date'], x['_sort_score']), reverse=True)
early_rows = sorted([row for row in results if row.get('stage') == '整理末端'], key=lambda x: (x['_sort_breakout_date'], x['_sort_pullback_date'], x['_sort_score']), reverse=True)
both_rows = sorted([row for row in results if row.get('stage') == '雙重共振'], key=lambda x: (x['_sort_breakout_date'], x['_sort_pullback_date'], x['_sort_score']), reverse=True)

top10 = results[:10]
top10_near_pivot = near_rows[:10]
top10_breakout = breakout_rows[:10]
top10_early_setup = early_rows[:10]
top10_both = both_rows[:10]

base = {'generated_at_utc': datetime.now(timezone.utc).isoformat(), 'data_sources': []}
merged = {
    'generated_at_utc': base.get('generated_at_utc'),
    'data_sources': base.get('data_sources', []),
    'run_config': {
        'mode': 'single-cron full-market',
        'requested_universe_shards': requested_universe_shards,
        'actual_universe_shards': actual_universe_shards,
        'worker_concurrency': int(os.environ.get('WORKER_CONCURRENCY', '0') or 0),
        'stage1_period': os.environ.get('STAGE1_PERIOD', ''),
        'stage1_batch': int(os.environ.get('STAGE1_BATCH', '0') or 0),
        'stage2_batch': int(os.environ.get('STAGE2_BATCH', '0') or 0),
        'stage2_shards_per_worker': int(os.environ.get('PER_WORKER_STAGE2_SHARDS', '0') or 0),
        'worker_stagger_seconds': float(os.environ.get('WORKER_STAGGER', '0') or 0),
    },
    'universe_total': universe_total,
    'liquid_count': len(unique_liquid),
    'deep_scan_count': deep_scan_count,
    'stage1_misses': stage1_misses,
    'stage2_misses': stage2_misses,
    'candidate_total': candidate_total,
    'stderr_log': str(artifact_dir / 'combined_stderr_note.txt'),
    'artifact_dir': str(artifact_dir),
    'requested_universe_shard_count': requested_universe_shards,
    'actual_universe_shard_count': actual_universe_shards,
    'shard_count': len(shard_summaries),
    'shards': shard_summaries,
    'results': results,
    'top10': top10,
    'top10_near_pivot': top10_near_pivot,
    'top10_breakout': top10_breakout,
    'top10_early_setup': top10_early_setup,
    'top10_both': top10_both,
}
    'generated_at_utc': base.get('generated_at_utc'),
    'data_sources': base.get('data_sources', []),
    'run_config': {
        'mode': 'single-cron full-market',
        'requested_universe_shards': requested_universe_shards,
        'actual_universe_shards': actual_universe_shards,
        'worker_concurrency': int(os.environ.get('WORKER_CONCURRENCY', '0') or 0),
        'stage1_period': os.environ.get('STAGE1_PERIOD', ''),
        'stage1_batch': int(os.environ.get('STAGE1_BATCH', '0') or 0),
        'stage2_batch': int(os.environ.get('STAGE2_BATCH', '0') or 0),
        'stage2_shards_per_worker': int(os.environ.get('PER_WORKER_STAGE2_SHARDS', '0') or 0),
        'worker_stagger_seconds': float(os.environ.get('WORKER_STAGGER', '0') or 0),
    },
    'universe_total': universe_total,
    'liquid_count': liquid_count,
    'deep_scan_count': deep_scan_count,
    'stage1_misses': stage1_misses,
    'stage2_misses': stage2_misses,
    'candidate_total': candidate_total,
    'stderr_log': str(artifact_dir / 'combined_stderr_note.txt'),
    'artifact_dir': str(artifact_dir),
    'requested_universe_shard_count': requested_universe_shards,
    'actual_universe_shard_count': actual_universe_shards,
    'shard_count': len(shards),
    'shards': shards,
    'results': results,
    'top10': top10,
    'top10_near_pivot': top10_near_pivot,
    'top10_breakout': top10_breakout,
    'top10_early_setup': top10_early_setup,
    'top10_both': top10_both,
}
prefilter_path = artifact_dir / 'prefilter_summary.json'
if prefilter_path.exists():
    try:
        merged['prefilter_summary'] = json.loads(prefilter_path.read_text(encoding='utf-8'))
    except Exception:
        pass

# 重新編號 shard 索引，避免所有 shard 都標記為 1
new_shards = []
for idx, s in enumerate(shards, start=1):
    s['shard'] = idx
    new_shards.append(s)
merged['shards'] = new_shards

(artifact_dir / 'final_output.json').write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding='utf-8')
notes = []
if failures:
    notes.append(f'註：本次全市場單-cron 分片有 {failures}/{actual_universe_shards} 個 worker 失敗（原請求 {requested_universe_shards} 片，實際建立 {actual_universe_shards} 片），以下為其餘成功 worker 匯總結果。')
(artifact_dir / 'combined_stderr_note.txt').write_text('\n'.join(notes), encoding='utf-8')
markdown = us_vcp_scan.render_markdown(merged)
if notes:
    # Write notes to stderr so they don't pollute stdout (which is captured as markdown report)
    import sys
    print('\n'.join(notes), file=sys.stderr)
    print(file=sys.stderr)
print(markdown)
PY