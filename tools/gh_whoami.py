"""gh_whoami — 用 token 問 GitHub「我是誰、這個 token 能看到哪些倉」，用來定位倉庫擁有者。

用法: $env:GH_PAT=(Get-Content ..\\.gh_pat -Raw).Trim(); python tools/gh_whoami.py [候選倉名 ...]
token 只從環境變數讀，不會印出來。
"""
from __future__ import annotations

import json
import os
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


def get(path: str, tok: str):
    r = urllib.request.Request(API + path)
    r.add_header("Authorization", f"Bearer {tok}")
    r.add_header("Accept", "application/vnd.github+json")
    r.add_header("X-GitHub-Api-Version", "2022-11-28")
    try:
        with urllib.request.urlopen(r, timeout=30) as x:
            return x.status, json.loads(x.read().decode("utf-8", "replace") or "{}")
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(raw or "{}")
        except Exception:  # noqa: BLE001
            return e.code, {"message": raw[:200]}


def main():
    tok = _tok_from_env()
    if not tok:
        print("沒 GH_PAT")
        return 2
    st, u = get("/user", tok)
    print(f"[whoami] HTTP {st} login={u.get('login')} id={u.get('id')} "
          f"type={u.get('type')} public_repos={u.get('public_repos')} "
          f"plan={u.get('plan', {}).get('name') if isinstance(u.get('plan'), dict) else None}")
    if st != 200:
        print("   ", u.get("message"))

    st, lst = get("/user/repos?per_page=100&sort=updated", tok)
    print(f"[token 可見的倉] HTTP {st}")
    if st == 200:
        for x in lst:
            print(f"    {x['full_name']:<42} private={x['private']!s:<5} "
                  f"default={x['default_branch']:<7} pushed={x['pushed_at'][:16]} "
                  f"pages={x['has_pages']}")
        if not lst:
            print("    （空 → fine-grained token 只授權了被勾選的倉，沒勾任何倉或被撤銷）")
    else:
        print("   ", lst.get("message"))

    for cand in sys.argv[1:] or ["ogtyik/us-all-scanner", "ageminisd/us-all-scanner",
                                 "cybergpxsee/us-all-scanner"]:
        st, d = get("/repos/" + cand, tok)
        if st == 200:
            print(f"[probe {cand}] HTTP 200 private={d['private']} default={d['default_branch']} "
                  f"pushed={d['pushed_at'][:16]} pages={d['has_pages']}")
        else:
            print(f"[probe {cand}] HTTP {st} {d.get('message')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
