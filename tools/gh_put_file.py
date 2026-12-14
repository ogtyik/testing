"""gh_put_file — 用 Contents API 對倉庫單一檔案做「外科手術式」commit（不推整個歷史，不覆蓋別檔）。

用法: $env:GH_PAT=(Get-Content ..\\.gh_pat -Raw).Trim()
      python tools/gh_put_file.py --owner ogtyik --repo testing --branch main \
             --path .github/workflows/scan.yml --local .github/workflows/scan.yml \
             --message "fix: 觸發 workflow 重新解析"
      python tools/gh_put_file.py ... --delete          # 刪檔（需要先拿 sha）
      python tools/gh_put_file.py ... --list            # 列 main 的完整檔案樹
"""
from __future__ import annotations

import argparse
import base64
import json
import os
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
        with urllib.request.urlopen(r, timeout=60) as x:
            raw = x.read().decode("utf-8", "replace")
            return x.status, (json.loads(raw) if raw.strip() else {})
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(raw or "{}")
        except Exception:  # noqa: BLE001
            return e.code, {"message": raw[:300]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--owner", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--branch", default="main")
    ap.add_argument("--path", default="")
    ap.add_argument("--local", default="")
    ap.add_argument("--message", default="update")
    ap.add_argument("--delete", action="store_true")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    tok = _tok_from_env()
    if not tok:
        print("沒 GH_PAT")
        return 2

    if a.list:
        st, ref = call("GET", f"/repos/{a.owner}/{a.repo}/git/refs/heads/{a.branch}", tok)
        if st != 200:
            print(f"branch HTTP {st}: {ref.get('message')}")
            return 1
        sha = ref["object"]["sha"]
        st, tree = call("GET", f"/repos/{a.owner}/{a.repo}/git/trees/{sha}?recursive=1", tok)
        print(f"HEAD {sha[:8]}  HTTP {st}  truncated={tree.get('truncated')}")
        for t in tree.get("tree", []):
            if t["type"] == "blob":
                print(f"    {t['path']:<60} {t.get('size', 0):>9}")
        return 0

    cur_sha = None
    st, doc = call("GET", f"/repos/{a.owner}/{a.repo}/contents/{a.path}?ref={a.branch}", tok)
    if st == 200:
        cur_sha = doc["sha"]
    if a.delete:
        if not cur_sha:
            print(f"要刪的 {a.path} 不存在")
            return 1
        st, res = call("DELETE", f"/repos/{a.owner}/{a.repo}/contents/{a.path}", tok,
                       {"branch": a.branch, "message": a.message, "sha": cur_sha})
        print(f"DELETE {a.path}: HTTP {st} {res.get('message', '')}")
        return 0 if st in (200, 201) else 1

    raw = open(a.local, "rb").read()
    body = {"branch": a.branch, "message": a.message,
            "content": base64.b64encode(raw).decode()}
    if cur_sha:
        body["sha"] = cur_sha
    st, res = call("PUT", f"/repos/{a.owner}/{a.repo}/contents/{a.path}", tok, body)
    commit = (res.get("commit") or {}).get("sha", "")
    print(f"{'UPDATE' if cur_sha else 'CREATE'} {a.path}: HTTP {st} commit={commit[:8]} "
          f"{res.get('message', '')} bytes={len(raw)}")
    return 0 if st in (200, 201) else 1


if __name__ == "__main__":
    raise SystemExit(main())
