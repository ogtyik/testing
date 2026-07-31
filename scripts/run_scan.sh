#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
OUT_DIR="${OUT_DIR:-$ROOT_DIR/output}"
mkdir -p "$OUT_DIR"

TS="$(date -u +%Y%m%dT%H%M%SZ)"
RUN_DIR="$OUT_DIR/$TS"
mkdir -p "$RUN_DIR/artifacts"

STDERR_PATH="$RUN_DIR/pullback_scan.stderr.log"
JSON_PATH="$RUN_DIR/pullback_scan.json"
MD_PATH="$RUN_DIR/pullback_scan.md"
ARTIFACT_DIR="$RUN_DIR/artifacts"

EXTRA_ARGS=()
[[ -n "${HERMES_SCAN_MAX_SYMBOLS:-}" ]] && EXTRA_ARGS+=(--max-symbols "$HERMES_SCAN_MAX_SYMBOLS")
[[ -n "${HERMES_SCAN_SHARDS:-}" ]] && EXTRA_ARGS+=(--shards "$HERMES_SCAN_SHARDS")
[[ -n "${HERMES_SCAN_STAGE1_PERIOD:-}" ]] && EXTRA_ARGS+=(--stage1-period "$HERMES_SCAN_STAGE1_PERIOD")
[[ -n "${HERMES_SCAN_STAGE1_BATCH:-}" ]] && EXTRA_ARGS+=(--stage1-batch "$HERMES_SCAN_STAGE1_BATCH")
[[ -n "${HERMES_SCAN_STAGE2_BATCH:-}" ]] && EXTRA_ARGS+=(--stage2-batch "$HERMES_SCAN_STAGE2_BATCH")

python "$ROOT_DIR/hk_pattern_scan.py" \
  --format json \
  --stderr-path "$STDERR_PATH" \
  --artifact-dir "$ARTIFACT_DIR" \
  "${EXTRA_ARGS[@]}" \
  > "$JSON_PATH"

python "$ROOT_DIR/scripts/render_report.py" "$JSON_PATH" "$MD_PATH"

printf '\n\n---\n產物目錄：%s\nMarkdown：%s\nJSON：%s\n日誌：%s\n分片目錄：%s\n' \
  "$RUN_DIR" "$MD_PATH" "$JSON_PATH" "$STDERR_PATH" "$ARTIFACT_DIR"
