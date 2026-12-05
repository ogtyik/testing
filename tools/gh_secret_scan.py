"""gh_secret_scan — 掃某个 ref 的檔案樹，找出可能外洩的 webhook / API key / token。

倉庫轉公開前（或誤轉公開後）都該跑一次：刪除檔案不等於從歷史消失。

用法: $env:GH_PAT=(Get-Content ..\\.gh_pat -Raw).Trim()
      python tools/gh_secret_scan.py --owner ogtyik --repo testing --ref bb4c0ef
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import urllib.error
import urllib.request



def _tok_from_env() -> str:
    """只取第一個 token（去掉空白/換行/BOM），避免多行內容被當成 header 值而外洩在錯誤訊息裡。"""
    import os as _os
    raw = _os.environ.get("GH_PAT") or _os.environ.get("GH_TOKEN") or ""
    for line in raw.replace("\ufeff", "").splitlines():
        line = line.strip()
        if line.lower().startswith(("ghp_", "github_pat_", "gho_", "ghu_", "ghs_")):
            return line
    parts = raw.replace("\ufeff", "").split()
    return parts[0].strip() if parts else ""
API = "https://api.github.com"

PATTERNS = [
    ("discord webhook", re.compile(r"https://discord(?:app)?\.com/api/webhooks/[\w-]+/[\w-]+")),
    ("telegram bot token", re.compile(r"https://api\.telegram\.org/bot\d+:[\w-]+")),
    ("github token", re.compile(r"(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|gho_[A-Za-z0-9]{20,})")),
    ("openai/anthropic key", re.compile(r"sk-(?:proj-)?[A-Za-z0-9_\-]{20,}")),
    ("aws key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("generic secret assign", re.compile(r"(?i)\b(api[_-]?key|secret|token|password|webhook)\b['\"]?\s*[:=]\s*['\"][^'\"]{12,}['\"]")),
    ("slack webhook", re.compile(r"https://hooks\.slack\.com/services/T[\w-]+/B[\w-]+/[\w-]+")),
]

SKIP_EXT = (".png", ".jpg", ".jsonl", ".pkl", ".zip", ".xlsx", ".csv", ".min.js", ".parquet", ".ico")


def call(path: str, tok: str):
    r = urllib.request.Request(API + path)
    r.add_header("Authorization", f"Bearer {tok}")
    r.add_header("Accept", "application/vnd.github+json")
    try:
        with urllib.request.urlopen(r, timeout=120) as x:
            return x.status, json.loads(x.read().decode("utf-8", "replace") or "{}")
    except urllib.error.HTTPError as e:
        return e.code, {"message": e.read().decode("utf-8", "replace")[:200]}


def redact(s: str) -> str:
    return re.sub(r"([A-Za-z0-9_\-]{6})[A-Za-z0-9_\-]{6,}", r"\1…<截斷>", s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--owner", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--ref", required=True)
    a = ap.parse_args()
    tok = _tok_from_env()
    if not tok:
        print("沒 GH_PAT")
        return 2

    st, tree = call(f"/repos/{a.owner}/{a.repo}/git/trees/{a.ref}?recursive=1", tok)
    if st != 200:
        print(f"tree HTTP {st}: {tree.get('message')}")
        return 1
    blobs = [t for t in tree.get("tree", []) if t["type"] == "blob"
             and not t["path"].lower().endswith(SKIP_EXT) and t.get("size", 0) < 900_000]
    print(f"掃 {a.ref} 的 {len(blobs)} 個文字檔（跳過二進位/超大檔）")

    hits = 0
    for t in blobs:
        st, b = call(f"/repos/{a.owner}/{a.repo}/git/blobs/{t['sha']}", tok)
        if st != 200:
            continue
        try:
            txt = base64.b64decode(b.get("content", "")).decode("utf-8")
        except Exception:  # noqa: BLE001
            continue
        for label, pat in PATTERNS:
            for m in pat.finditer(txt):
                ln = txt[:m.start()].count("\n") + 1
                line = txt.splitlines()[ln - 1].strip() if ln <= len(txt.splitlines()) else ""
                print(f"  HIT {label:<22} {t['path']}:{ln}  {redact(line)[:180]}")
                hits += 1
    print(f"\n合計 {hits} 處可疑。注意：這只代表該 ref 的檔案，倉庫所有歷史 commit 都要一併考慮。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
