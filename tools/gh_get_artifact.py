"""gh_get_artifact — 列出某次 run 的 artifact 並下載成 zip（私倉沒 Pages 時用這條拿看板）。

用法: $env:GH_PAT=(Get-Content ..\\.gh_pat -Raw).Trim()
      python tools/gh_get_artifact.py --owner ogtyik --repo testing --run 3
      python tools/gh_get_artifact.py --owner ogtyik --repo testing --latest --out ..\_scratch\site.zip
"""
from __future__ import annotations

import argparse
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


def call(path: str, tok: str, raw: bool = False, follow: bool = True):
    r = urllib.request.Request(API + path)
    r.add_header("Authorization", f"Bearer {tok}")
    r.add_header("Accept", "application/vnd.github+json")
    try:
        with urllib.request.urlopen(r, timeout=300) as x:
            data = x.read()
            return x.status, (data if raw else json.loads(data.decode("utf-8", "replace") or "{}"))
    except urllib.error.HTTPError as e:
        return e.code, e.read() if raw else {"message": e.read().decode("utf-8", "replace")[:300]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--owner", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--run", type=int, help="run_number")
    ap.add_argument("--latest", action="store_true", help="最近一次 run")
    ap.add_argument("--name", default="", help="只下載符合此名稱的 artifact")
    ap.add_argument("--out", default="", help="存檔路徑（.zip）")
    a = ap.parse_args()
    tok = _tok_from_env()
    if not tok:
        print("沒 GH_PAT")
        return 2
    base = f"/repos/{a.owner}/{a.repo}"

    if a.latest or a.run:
        st, d = call(f"{base}/actions/runs?per_page=100", tok)
        runs = d.get("workflow_runs", [])
        if a.latest:
            run = runs[0] if runs else None
        else:
            run = next((w for w in runs if w["run_number"] == a.run), None)
        if not run:
            print(f"找不到 run（{a.run if a.run else 'latest'}）")
            return 1
        print(f"run #{run['run_number']} id={run['id']} {run['name']} {run['status']}/{run.get('conclusion')}")
    else:
        print("要帶 --run <號> 或 --latest")
        return 2

    st, ad = call(f"{base}/actions/runs/{run['id']}/artifacts", tok)
    if st != 200:
        print(f"artifacts HTTP {st}: {ad.get('message')}")
        return 1
    arts = ad.get("artifacts", [])
    print(f"artifact {len(arts)} 個")
    for x in arts:
        print(f"    {x['name']:<40} {x.get('size_in_bytes', 0)/1e6:.2f} MB  "
              f"expired={x.get('expired')}  id={x['id']}")
    if not arts:
        return 1

    target = arts[0]
    if a.name:
        target = next((x for x in arts if a.name in x["name"]), None)
        if not target:
            print(f"沒有名稱含 {a.name} 的 artifact")
            return 1
    out = a.out or f"_artifact_{target['name']}.zip"
    # archive_download_url 會 302 到 Azure blob；帶 Authorization 轉發會被 blob 端拒（InvalidAuthenticationInfo），
    # 所以先不跟隨轉發，再對 Location 用「不帶 token」的要求抓檔。
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None

    opener = urllib.request.build_opener(NoRedirect)
    r = urllib.request.Request(API + f"{base}/actions/artifacts/{target['id']}/zip")
    r.add_header("Authorization", f"Bearer {tok}")
    r.add_header("Accept", "application/vnd.github+json")
    try:
        opener.open(r, timeout=120)
        print("預期 302 卻拿到 200，請檢查 API 行為")
        return 1
    except urllib.error.HTTPError as e:
        if e.code not in (301, 302, 303, 307, 308):
            print(f"artifact zip HTTP {e.code}: {e.read().decode('utf-8','replace')[:200]}")
            return 1
        loc = e.headers.get("Location")
    raw = urllib.request.Request(loc)
    try:
        with urllib.request.urlopen(raw, timeout=600) as x:
            blob = x.read()
    except urllib.error.HTTPError as e:
        print(f"blob 下載 HTTP {e.code}: {e.read().decode('utf-8','replace')[:200]}")
        return 1
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "wb") as fh:
        fh.write(blob)
    print(f"已存 {out}  {len(blob)/1e6:.2f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
