#!/usr/bin/env bash
# run_all.sh — CI 總入口：切 shard → N 併發 worker（六掃描器同跑）→ combine 出 site/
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
# 2026-12-05：預設清單補上 bottom_base（底部橫盤）——先前只改 scanner_worker 的
# SCANNER_MODULES 登記，這裡的 CI 預設沒跟著加，導致 Actions 跑起來永遠沒有底部橫盤。
SCANNERS=${HERMES_SCAN_LIST:-fake_breakout,pullback,vcp,head_shoulder,momentum,bottom_base}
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

# 2026-12-06（魔搭複核 infra#1）：worker 退出碼過去沒人收——shard 崩了會靜默縮小股票池、
# CI 仍綠。逐 shard 檢查 JSON 產出，缺檔就 fail（stderr log 指路）。
missing=0
for f in "$SH"/symbols_*.txt; do
  n=$(basename "$f" .txt); n=${n#symbols_}
  if [ ! -s "$SH/worker_$n.json" ]; then
    echo "::error::worker_$n.json 缺失或空 — shard $n 失敗（詳見 $OUT/worker_${n}_stderr.log）"
    missing=$((missing+1))
  fi
done
if [ "$missing" -gt 0 ]; then
  echo "::error::$missing 個 shard 沒有產出 — 結果不完整，CI fail（重跑即可；worker 對單股下載失敗自有 graceful 路徑，會走到這裡的是 worker 層崩潰）"
  exit 1
fi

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
