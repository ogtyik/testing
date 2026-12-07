#!/usr/bin/env bash
# deploy_pages.sh — 把 site/ 的成品推到 public 倉（GitHub Pages）。
#
# 需要（Actions 裡由 secrets/vars 提供，名稱與美股版一致）：
#   PAGES_REPO=owner/public-repo      例：ogtyik/hk-all-scanner-site
#   DEPLOY_TOKEN=<fine-grained PAT>   只授權那個 public 倉、Contents: Read and write
#   PAGES_BRANCH（選填，預設 main）、SITE_DIR（選填，預設 site）
#   DRY_RUN=1                        只打包與算 commit 訊息，不推送（本機驗实用）
#
# 推的是 orphan 提交（只含成品），public 倉不會出現源碼或抓數腳本。
# 兩件美股版沒做、港版必做的事：
#   1) **保留遠端的 CNAME／README**：orphan push -f 會把 main 整個換掉，
#      CNAME 不見 → 自訂網域（hkscanner.geminix.ccwu.cc）就斷。
#   2) 放 **.nojekyll**：不關的話 Jekyll 會重建站台、去處理 data/klines/ 那上百個 .json。
set -uo pipefail
cd "$(dirname "$0")/.."

SITE_DIR=${SITE_DIR:-site}
BRANCH=${PAGES_BRANCH:-main}
DRY_RUN=${DRY_RUN:-0}

if [ -z "${PAGES_REPO:-}" ] && [ -z "${PAGES_REMOTE:-}" ]; then
  echo "::error::需要 PAGES_REPO=owner/repo（或 PAGES_REMOTE）"; exit 2
fi
if [ -z "${DEPLOY_TOKEN:-}" ] && [ -z "${PAGES_REMOTE:-}" ] && [ "$DRY_RUN" != "1" ]; then
  echo "::error::需要 secret DEPLOY_TOKEN（fine-grained PAT，只給 public 倉 Contents 讀寫）"; exit 2
fi
if [ ! -d "$SITE_DIR" ] || [ ! -f "$SITE_DIR/index.html" ]; then
  echo "::error::$SITE_DIR 不存在或缺 index.html（先跑 run_local.py / combine.py）"; exit 2
fi

OWNER_REPO=${PAGES_REPO:-}
ANON=${PAGES_FETCH_URL:-https://github.com/${OWNER_REPO}.git}
REMOTE=${PAGES_REMOTE:-https://x-access-token:${DEPLOY_TOKEN:-}@github.com/${OWNER_REPO}.git}

WORK=$(mktemp -d)/site-deploy
mkdir -p "$WORK"
git init -q "$WORK"

# ---- 1) 保留遠端已有的 CNAME／README（讀匿名 URL，不需要 token）----
#      抓不到就中止：orphan push 會把 CNAME 抹掉、自訂網域跟著斷。
FETCHED=0
if [ -n "$ANON" ]; then
  for try in 1 2 3; do
    if git -C "$WORK" fetch -q --depth=1 "$ANON" "$BRANCH"; then FETCHED=1; break; fi
    echo "[retry $try/3] fetch $ANON $BRANCH 失敗"; sleep 2
  done
fi
if [ "$FETCHED" = "1" ]; then
  for f in CNAME README.md; do
    if git -C "$WORK" cat-file -e "FETCH_HEAD:$f" 2>/dev/null; then
      git -C "$WORK" show "FETCH_HEAD:$f" > "$WORK/$f" && echo "[keep] 由遠端保留 $f"
    fi
  done
  git -C "$WORK" cat-file -e FETCH_HEAD:CNAME 2>/dev/null || echo "[info] 遠端沒有 CNAME（自訂網域沒設或還沒進倉）"
elif [ "${ALLOW_EMPTY_REMOTE:-0}" = "1" ]; then
  echo "[warn] 讀不到遠端 ${BRANCH}，但 ALLOW_EMPTY_REMOTE=1 → 照樣推（全新倉用）"
else
  echo "::error::讀不到遠端 ${PAGES_REPO}:${BRANCH}（試了 3 次）。中止，避免 orphan push 把 CNAME 抹掉。"
  echo "  先確認 PAGES_REPO 拼字（ogtyik/hk-all-scanner-site，是 scann**er**）與網路；"
  echo "  若這是全新空倉、要硬推，加 ALLOW_EMPTY_REMOTE=1。"
  rm -rf "$(dirname "$WORK")"; exit 3
fi

# ---- 2) 拷成品，排掉不該進站的東西 ----
cp -R "$SITE_DIR"/. "$WORK"/
rm -f "$WORK/.gitignore" "$WORK/start_board.bat"
find "$WORK" -maxdepth 2 -name '_shot*' -delete
[ "${NO_STANDALONE:-0}" = "1" ] && rm -f "$WORK/board-standalone.html"
: > "$WORK/.nojekyll"

# ---- 3) commit 訊息用榜單自己的元資料（Actions 上有 python3；本機 git-bash 可能只有 node）----
RS="$(cd "$SITE_DIR" && pwd)"
# 本機 git-bash 的 python3 常常是 Microsoft Store 的假佔位（跑起來就失敗），所以用「能不能真的跑」來選
if python3 -c 'import sys' >/dev/null 2>&1; then
  HITS=$(python3 - "$RS/data/results.json" <<'PY' 2>/dev/null || echo "? ? ?"
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
m, ss = d["meta"], d["meta"].get("short_sell", {})
print(m.get("as_of_trade_date", "?"), len(d.get("hits", [])),
      f"{ss.get('short_hits', 0)}筆做空/不可賣空{ss.get('short_not_eligible', 0)}/名單{ss.get('flags_as_of', '-')}")
PY
)
elif command -v node >/dev/null 2>&1; then
  HITS=$(node -e 'const d=require(process.argv[1]);const s=d.meta.short_sell||{};
    console.log(d.meta.as_of_trade_date, d.hits.length,
      `${s.short_hits}筆做空/不可賣空${s.short_not_eligible}/名單${s.flags_as_of}`)' "$RS/data/results.json" 2>/dev/null || echo "? ? ?")
else
  HITS="? ? ?"
fi
AS_OF=$(echo "$HITS" | cut -d' ' -f1); NHITS=$(echo "$HITS" | cut -d' ' -f2); SINFO=$(echo "$HITS" | cut -d' ' -f3-)
NFILES=$(find "$WORK" -type f -not -path "*/.git/*" | wc -l | tr -d ' ')
SIZE=$(du -sm "$WORK" | cut -f1)
echo "[stage] ${NFILES} 檔 / ${SIZE} MB → ${PAGES_REPO:-$REMOTE}:${BRANCH}"
echo "[msg ] site ${AS_OF}｜命中 ${NHITS}｜${SINFO}｜$(date -u +%Y-%m-%dT%H:%M:%SZ)"

if [ "$DRY_RUN" = "1" ]; then
  echo "[dry-run] 未推送。大檔："
  find "$WORK" -type f -not -path "*/.git/*" -printf "%s %p\n" | sort -rn | head -3 | sed 's/^/  /'
  rm -rf "$(dirname "$WORK")"
  exit 0
fi

git -C "$WORK" -c user.name="hk-all-scanner-ci" -c user.email="github-actions@users.noreply.github.com" add -A
git -C "$WORK" -c user.name="hk-all-scanner-ci" -c user.email="github-actions@users.noreply.github.com" \
    commit -q -m "site ${AS_OF}｜命中 ${NHITS}｜${SINFO}｜$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
  || { echo "無變化，跳過推送"; rm -rf "$(dirname "$WORK")"; exit 0; }

if git -C "$WORK" rev-parse -q --verify HEAD >/dev/null; then
  git -C "$WORK" push -f "$REMOTE" "HEAD:${BRANCH}" || { echo "::error::推送到 ${PAGES_REPO:-$REMOTE} 失敗"; rm -rf "$(dirname "$WORK")"; exit 1; }
fi
rm -rf "$(dirname "$WORK")"

OWNER=${PAGES_REPO%%/*}
URL="https://$(echo "${OWNER:-localhost}" | tr 'A-Z' 'a-z').github.io/${PAGES_REPO##*/}/"
echo "已推送 site/ → ${PAGES_REPO:-$REMOTE}:${BRANCH}"
echo "看板網址：$URL"
if [ -n "${GITHUB_OUTPUT:-}" ]; then
  echo "url=$URL" >> "$GITHUB_OUTPUT"
fi
