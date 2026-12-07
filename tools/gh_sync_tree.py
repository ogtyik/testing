"""gh_sync_tree — 把本地 git 追蹤的檔案樹，一次 commit 覆蓋到遠端分支（多檔 = 一個 commit）。

比逐檔 Contents API 快，也不會留下一堆「1」「2」commit；遠端不屬於本地的檔案會列進刪除清單。

用法:
  $env:GH_PAT=(Get-Content ..\\.gh_pat -Raw).Trim()
  python tools/gh_sync_tree.py --owner ogtyik --repo testing --branch main --dry-run
  python tools/gh_sync_tree.py --owner ogtyik --repo testing --branch main --message "sync us-all-scanner"
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import subprocess
import sys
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


def call(method: str, path: str, tok: str, body=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(API + path, data=data, method=method)
    r.add_header("Authorization", f"Bearer {tok}")
    r.add_header("Accept", "application/vnd.github+json")
    r.add_header("X-GitHub-Api-Version", "2022-11-28")
    if data:
        r.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(r, timeout=180) as x:
            raw = x.read().decode("utf-8", "replace")
            return x.status, (json.loads(raw) if raw.strip() else {})
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(raw or "{}")
        except Exception:  # noqa: BLE001
            return e.code, {"message": raw[:500]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--owner", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--branch", default="main")
    ap.add_argument("--message", default="sync us-all-scanner")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    tok = _tok_from_env()
    if not tok:
        print("沒 GH_PAT")
        return 2

    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(here)
    files = subprocess.run(["git", "ls-files"], cwd=root, capture_output=True, text=True).stdout.split()
    local = {}
    for f in files:
        p = os.path.join(root, f.replace("/", os.sep))
        local[f] = open(p, "rb").read()
    print(f"本地追蹤 {len(local)} 檔，合計 {sum(len(v) for v in local.values())/1e6:.2f} MB")

    st, ref = call("GET", f"/repos/{a.owner}/{a.repo}/git/refs/heads/{a.branch}", tok)
    if st != 200:
        print(f"ref HTTP {st}: {ref.get('message')}")
        return 1
    commit_sha = ref["object"]["sha"]
    st, com = call("GET", f"/repos/{a.owner}/{a.repo}/git/commits/{commit_sha}", tok)
    if st != 200:
        print(f"commit HTTP {st}: {com.get('message')}")
        return 1
    base_tree = com["tree"]["sha"]

    st, tree = call("GET", f"/repos/{a.owner}/{a.repo}/git/trees/{base_tree}?recursive=1", tok)
    if st != 200:
        print(f"tree HTTP {st}: {tree.get('message')}")
        return 1
    remote = {t["path"]: t["sha"] for t in tree.get("tree", []) if t["type"] == "blob"}
    to_del = sorted(p for p in remote if p not in local)
    to_add = sorted(p for p in local if p not in remote)
    to_mod = sorted(p for p in local if p in remote)
    print(f"遠端 {len(remote)} 檔 → 新增 {len(to_add)}、覆蓋 {len(to_mod)}、刪除 {len(to_del)}")
    for p in to_del[:400]:
        print("   DEL", p)

    if a.dry_run:
        print("(dry-run，沒動遠端)")
        return 0

    # Trees API 的 content 欄位要「原始文字」，不是 base64；一律走 blobs API（encoding=base64）
    # 先建 blob 再在 tree 裡引用 sha，這樣連二進位檔都安全。
    entries = []
    for i, p in enumerate(sorted(local), 1):
        st, bl = call("POST", f"/repos/{a.owner}/{a.repo}/git/blobs", tok,
                      {"content": base64.b64encode(local[p]).decode(), "encoding": "base64"})
        if st not in (201, 200):
            print(f"blob {p} HTTP {st}: {bl.get('message')}")
            return 1
        entries.append({"path": p, "mode": "100644", "type": "blob", "sha": bl["sha"]})
        if i % 20 == 0:
            print(f"   blobs {i}/{len(local)}")
    entries += [{"path": p, "mode": "100644", "type": "blob", "sha": None} for p in to_del]
    st, nt = call("POST", f"/repos/{a.owner}/{a.repo}/git/trees", tok,
                  {"base_tree": base_tree, "tree": entries})
    if st != 201:
        print(f"new tree HTTP {st}: {nt.get('message')}")
        return 1
    st, nc = call("POST", f"/repos/{a.owner}/{a.repo}/git/commits", tok,
                  {"message": a.message, "tree": nt["sha"], "parents": [commit_sha]})
    if st != 201:
        print(f"new commit HTTP {st}: {nc.get('message')}")
        return 1
    st, rr = call("PATCH", f"/repos/{a.owner}/{a.repo}/git/refs/heads/{a.branch}", tok,
                  {"sha": nc["sha"]})
    if st != 200:
        print(f"update ref HTTP {st}: {rr.get('message')}")
        return 1
    print(f"DONE commit={nc['sha'][:8]} tree={nt['sha'][:8]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
