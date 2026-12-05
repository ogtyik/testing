#!/usr/bin/env bash
# run_all.sh — CI 總入口：切 shard → N 併發 worker（四掃描器同跑）→ combine 出 site/
set -uo pipefail
cd "$(dirname "$0")/.."

STAMP=${HERMES_RUN_STAMP:-$(date -u +%Y%m%dT%H%M%SZ)}
OUT=output/$STAMP
SH=$OUT/shards
mkdir -p "$SH"

UNIVERSE_SHARDS=${HERMES_SCAN_UNIVERSE_SHARDS:-18}
CONC=${HERMES_SCAN_WORKER_CONCURRENCY:-6}
STAGGER=${HERMES_SCAN_WORKER_STAGGER:-0.5}
MAX_SYMBOLS=${HERMES_SCAN_MAX_SYMBOLS:-0}
SCANNERS=${HERMES_SCAN_LIST:-fake_breakout,pullback,vcp,head_shoulder,momentum}
PERIOD=${HERMES_SCAN_STAGE2_PERIOD:-2y}

python scripts/make_shards.py --out-dir "$SH" --shards "$UNIVERSE_SHARDS"

jobs_run=0
for f in "$SH"/symbols_*.txt; do
  n=$(basename "$f" .txt); n=${n#symbols_}
  args=(--shard-file "$f" --out "$SH/worker_$n.json" --scanners "$SCANNERS" --period "$PERIOD")
  if [ "$MAX_SYMBOLS" != "0" ]; then args+=(--max-symbols "$MAX_SYMBOLS"); fi
  python scanner_worker.py "${args[@]}" > "$OUT/worker_${n}_stdout.log" 2> "$OUT/worker_${n}_stderr.log" &
  jobs_run=$((jobs_run+1))
  sleep "$STAGGER"
  while [ "$(jobs -rp | wc -l)" -ge "$CONC" ]; do wait -n; done
done
wait

for f in "$OUT"/worker_*_stderr.log; do
  [ -s "$f" ] && echo "[stderr] $(basename "$f"): $(tail -c 400 "$f")"
done

STANDALONE=${HERMES_BUILD_STANDALONE:-off}
case "$(printf '%s' "$STANDALONE" | tr '[:upper:]' '[:lower:]')" in
  on|true|1|yes|y) STANDALONE=on ;;
  *) STANDALONE=off ;;
esac
python combine.py --shards-dir "$SH" --out-dir site --web-dir web --stamp "$STAMP" --standalone "$STANDALONE"
rc=$?
if [ "$rc" -ne 0 ]; then
  echo "::error::combine.py 失敗（exit $rc）→ site/ 沒產出，後面 Pages/Discord 拿到的東西不可信"
  exit "$rc"
fi
echo "SITE_READY output/$STAMP site/ standalone=$STANDALONE"
