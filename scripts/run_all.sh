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
WORKER_TIMEOUT=${HERMES_SCAN_WORKER_TIMEOUT:-$(python -c "from core import hermes_core as hc;print(int((hc.load_config('config/scan_config.yaml').get('worker') or {}).get('timeout_seconds',1500)))")}
# 2026-12-14：清單以 config 為唯一真源（core/registry.py + scan_config.yaml）。
# 舊版在這裡硬編碼六個引擎，yaml 的 enabled:false 對 CI 完全無效。
SCANNERS=${HERMES_SCAN_LIST:-$(python scripts/list_scanners.py)}
PERIOD=${HERMES_SCAN_STAGE2_PERIOD:-2y}

# 2026-12-14（audit P0-3）：--max-symbols 改成「全域截斷」傳給 make_shards；舊版傳給
# 每片 worker＝每片最多 N 隻，smoke_200 在 18 片時等於全量掃描。
shard_args=(--out-dir "$SH" --shards "$UNIVERSE_SHARDS")
if [ "$MAX_SYMBOLS" != "0" ]; then shard_args+=(--max-symbols "$MAX_SYMBOLS"); fi
python scripts/make_shards.py "${shard_args[@]}"

# 2026-12-19：SPY 基準只抓一次、18 個 shard 共用（過去每片各抓一次＝18 次重複請求，
# 是本輪 8 分 33 秒裡大約 30~60 秒的去處，也把 Yahoo 限流風險放大）。抓不到不致命：
# worker 收到空檔會自行退化，動量層 REL 欄留空，其餘引擎照跑。
BENCH_FILE="$OUT/bench_spy.json"
if python scripts/fetch_benchmark.py --symbol SPY --period 2y --out "$BENCH_FILE"; then
  BENCH_ARGS=(--bench-file "$BENCH_FILE")
else
  echo "::warning::SPY 基準抓取失敗，各 shard 將自行嘗試（動量層可能退化）"
  BENCH_ARGS=()
fi

jobs_run=0
for f in "$SH"/symbols_*.txt; do
  n=$(basename "$f" .txt); n=${n#symbols_}
  args=(--shard-file "$f" --out "$SH/worker_$n.json" --scanners "$SCANNERS" --period "$PERIOD")
  [ ${#BENCH_ARGS[@]} -gt 0 ] && args+=("${BENCH_ARGS[@]}")
  # 2026-12-14：單 shard 加硬超時，避免一檔卡死吃光 120 分鐘 job 預算。
  # 用子 shell 落 exit code 檔，timeout 的 124 與 worker 自身崩潰分得開。
  ( timeout "$WORKER_TIMEOUT" python scanner_worker.py "${args[@]}" \
      > "$OUT/worker_${n}_stdout.log" 2> "$OUT/worker_${n}_stderr.log"; \
    echo $? > "$SH/worker_${n}.rc" ) &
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

# 2026-12-19：K 線快取設天花板（逐檔已由 max_bars 裁剪，這裡處理孤兒檔與池子變大的情形）
python scripts/prune_kline_cache.py --dir data/cache/klines --shards-dir "$SH" \
  --max-age-days 45 --hard-cap 4000 || echo "::warning::K 線快取清理失敗（不影響本輪榜單）"

for f in "$OUT"/worker_*_stderr.log; do
  [ -s "$f" ] && echo "[stderr] $(basename "$f"): $(tail -c 400 "$f")"
done

# 2026-12-14：單 shard 超時/非零退出＝資料不完整，直接 fail（timeout 的 124 特別標出）
timeouts=0
for f in "$SH"/worker_*.rc; do
  [ -e "$f" ] || continue
  wrc=$(cat "$f")
  if [ "$wrc" = "124" ]; then
    echo "::error::$(basename "$f" .rc) 超時（>${WORKER_TIMEOUT}s）— 該片資料不完整"
    timeouts=$((timeouts+1))
  elif [ "$wrc" != "0" ]; then
    echo "::error::$(basename "$f" .rc) exit $wrc（詳見 ${OUT}/worker_$(basename "$f" .rc | sed 's/^worker_//')_stderr.log）"
    timeouts=$((timeouts+1))
  fi
done
if [ "$timeouts" -gt 0 ]; then
  echo "::error::$timeouts 個 shard 異常結束 — 本輪不發布"
  exit 1
fi

# 2026-12-14（audit P0-4）：抓數覆蓋率閘。限流/半途失敗時 worker 仍會寫 JSON，
# 沒有這道閘就會照樣發布一份「池子只剩一半」的榜單。HERMES_COVERAGE_STRICT=0 只警告。
COV_ARGS=()
[ -n "${HERMES_MIN_COVERAGE:-}" ] && COV_ARGS+=(--min-total "${HERMES_MIN_COVERAGE}")
[ -n "${HERMES_MIN_SHARD_COVERAGE:-}" ] && COV_ARGS+=(--min-shard "${HERMES_MIN_SHARD_COVERAGE}")
if ! python scripts/coverage_check.py "$SH" "${COV_ARGS[@]}"; then
  if [ "${HERMES_COVERAGE_STRICT:-1}" = "0" ]; then
    echo "::warning::覆蓋率不足，但 HERMES_COVERAGE_STRICT=0，繼續發布（榜單可能稀疏）"
  else
    echo "::error::覆蓋率不足 — 本輪不發布（先查 Yahoo 限流；確認要發就設 HERMES_COVERAGE_STRICT=0）"
    exit 2
  fi
fi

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

# 2026-12-14：信號台账（只在仓库里，不上看板）。失败不影响已生成的榜单。
if [ "${HERMES_LEDGER:-1}" != "0" ]; then
  python scripts/ledger.py update --site site --ledger data/ledger \
    || echo "::warning::ledger 更新失败（不影响榜单，历史统计本轮缺一次）"
fi
