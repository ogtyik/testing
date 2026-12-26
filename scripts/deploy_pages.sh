#!/usr/bin/env bash
# deploy_pages.sh — 把 site/ 的成品推到另一個（public）倉庫，給免費 GitHub Pages 用。
#
# 需要（GitHub Actions 裡用 secrets/vars 提供）：
#   PAGES_REPO=owner/public-repo   例：ogtyik/us-all-scanner-site
#   DEPLOY_TOKEN=<fine-grained PAT> 只授權那個 public 倉、權限 Contents: Read and write
#   SITE_DIR=site  PAGES_BRANCH=main  （可選）
#   PAGES_REMOTE=<自訂 remote URL>   （可選，測試用；預設 https://x-access-token:$DEPLOY_TOKEN@github.com/$PAGES_REPO.git）
#
# 推的是 orphan 提交（只含成品），public 倉不會出現任何源碼或抓取腳本。
set -uo pipefail
cd "$(dirname "$0")/.."

SITE_DIR=${SITE_DIR:-site}
BRANCH=${PAGES_BRANCH:-main}

if [ -z "${PAGES_REPO:-}" ] && [ -z "${PAGES_REMOTE:-}" ]; then
  echo "::error::需要 PAGES_REPO=owner/repo（或 PAGES_REMOTE）" ; exit 2
fi
if [ -z "${DEPLOY_TOKEN:-}" ] && [ -z "${PAGES_REMOTE:-}" ]; then
  echo "::error::需要 secret DEPLOY_TOKEN（fine-grained PAT，只給 public 倉 Contents 讀寫）" ; exit 2
fi
if [ ! -d "$SITE_DIR" ] || [ ! -f "$SITE_DIR/index.html" ]; then
  echo "::error::$SITE_DIR 不存在或缺 index.html（先跑 combine.py）" ; exit 2
fi

REMOTE=${PAGES_REMOTE:-https://x-access-token:${DEPLOY_TOKEN}@github.com/${PAGES_REPO}.git}
WORK=$(mktemp -d)/site-deploy
mkdir -p "$WORK"
git init -q "$WORK"
cp -R "$SITE_DIR"/. "$WORK"/
# 成品裡不該帶版本控制的東西
rm -rf "$WORK"/.gitignore

HITS=$(SITE_DIR="$SITE_DIR" python - <<'PY' 2>/dev/null || echo "? ?"
import json, os
try:
    p = os.path.join(os.environ.get("SITE_DIR", "site"), "data", "results.json")
    d = json.load(open(p, encoding="utf-8"))
    print(d["meta"].get("as_of_trade_date", "?"), len(d.get("hits", [])))
except Exception:
    print("? ?")
PY
)
AS_OF=${HITS% *}; NHITS=${HITS#* }

git -C "$WORK" -c user.name="us-all-scanner-ci" -c user.email="github-actions@users.noreply.github.com" add -A
git -C "$WORK" -c user.name="us-all-scanner-ci" -c user.email="github-actions@users.noreply.github.com" \
    commit -q -m "site ${AS_OF}｜命中 ${NHITS}｜$(date -u +%Y-%m-%dT%H:%M:%SZ)" || { echo "無變化，跳過推送"; }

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
