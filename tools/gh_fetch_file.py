"""gh_fetch_file — 把倉庫某個分支上的檔案原封不動抓下來（用於跟本地逐行 diff）。

用法: $env:GH_PAT=(Get-Content ..\\.gh_pat -Raw).Trim()
      python tools/gh_fetch_file.py --owner ogtyik --repo testing \
             --path .github/workflows/scan.yml --ref main --out ..\\_scratch\\scan_gh.yml
"""
from __future__ import annotations

import argparse
import base64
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
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--owner", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--path", required=True)
    ap.add_argument("--ref", default="main")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    tok = _tok_from_env()
    url = (f"https://api.github.com/repos/{a.owner}/{a.repo}/contents/{a.path}?ref={a.ref}")
    r = urllib.request.Request(url)
    r.add_header("Authorization", f"Bearer {tok}")
    r.add_header("Accept", "application/vnd.github+json")
    r.add_header("X-GitHub-Api-Version", "2022-11-28")
    try:
        with urllib.request.urlopen(r, timeout=40) as x:
            doc = json.loads(x.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        print(f"HTTP {e.code}: {e.read().decode('utf-8','replace')[:300]}")
        return 1
    content = base64.b64decode(doc["content"]).decode("utf-8", "replace")
    with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(content)
    print(f"已存 {a.out}  bytes={len(content.encode('utf-8'))}  "
          f"sha={doc.get('sha')}  lines={content.count(chr(10)) + 1}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
