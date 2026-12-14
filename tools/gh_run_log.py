"""gh_run_log — 抓某次 Actions run 的 job/step 結論與 log 尾聲，定位失敗步驟。

用法: $env:GH_PAT=(Get-Content ..\\.gh_pat -Raw).Trim()
      python tools/gh_run_log.py --owner ogtyik --repo testing            # 列最近 5 次 run
      python tools/gh_run_log.py --owner ogtyik --repo testing --run 1    # 該 run 的 step 結論 + log 尾
      python tools/gh_run_log.py --owner ogtyik --repo testing --run 1 --grep "Traceback" --tail 120
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import sys
import urllib.error
import urllib.request
import zipfile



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


def call(path: str, tok: str, raw: bool = False):
    r = urllib.request.Request(API + path)
    r.add_header("Authorization", f"Bearer {tok}")
    r.add_header("Accept", "application/vnd.github+json")
    r.add_header("X-GitHub-Api-Version", "2022-11-28")
    try:
        with urllib.request.urlopen(r, timeout=180) as x:
            data = x.read()
            return x.status, (data if raw else json.loads(data.decode("utf-8", "replace") or "{}"))
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--owner", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--run", type=int, help="run_number（不是 run_id）")
    ap.add_argument("--latest", action="store_true", help="用最新一次 run（避免與已刪 workflow 的 run_number 撞號）")
    ap.add_argument("--name", default="", help="只看名稱含此字串的 run")
    ap.add_argument("--tail", type=int, default=60)
    ap.add_argument("--grep", default="")
    ap.add_argument("--list-jobs", action="store_true")
    a = ap.parse_args()
    tok = _tok_from_env()
    if not tok:
        print("沒 GH_PAT")
        return 2
    base = f"/repos/{a.owner}/{a.repo}"

    if a.run is None and not a.latest:
        st, d = call(f"{base}/actions/runs?per_page=6", tok)
        print(f"runs HTTP {st}")
        for w in d.get("workflow_runs", []):
            print(f"  #{w['run_number']:<4} id={w['id']} {w['name']:<28} {w['status']}/{w.get('conclusion')} "
                  f"event={w['event']} head={w['head_branch']}@{w['head_sha'][:7]} {w['created_at']}")
            print(f"        url={w['html_url']}")
        return 0

    st, d = call(f"{base}/actions/runs?per_page=100", tok)
    pool = [w for w in d.get("workflow_runs", []) if not a.name or a.name in w["name"]]
    if a.latest:
        run = pool[0] if pool else None
    else:
        run = next((w for w in pool if w["run_number"] == a.run), None)
    if not run:
        print(f"找不到 run #{a.run}")
        return 1
    rid = run["id"]
    print(f"run #{a.run} id={rid} {run['name']} {run['status']}/{run.get('conclusion')} "
          f"head={run['head_sha'][:7]} event={run['event']}  {run['html_url']}")

    st, jd = call(f"{base}/actions/runs/{rid}/jobs", tok)
    for j in jd.get("jobs", []):
        print(f"  job: {j['name']}  {j['status']}/{j.get('conclusion')}")
        for s in j.get("steps", []):
            print(f"     - {s['number']:>2} {s['name']:<38} {s['status']}/{s.get('conclusion')}")
        jid = j["id"]
        st, ld = call(f"{base}/actions/jobs/{jid}/logs", tok, raw=True)
        if st != 200:
            print(f"     (job log HTTP {st})")
            continue
        text = ld.decode("utf-8", "replace") if isinstance(ld, (bytes, bytearray)) else str(ld)
        lines = [re.sub(r"^\d{4}-\d{2}-\d{2}T[\d:.]+Z ", "", l) for l in text.splitlines()]
        if a.grep:
            hit = [l for l in lines if re.search(a.grep, l)]
            print(f"     grep '{a.grep}' 命中 {len(hit)} 行：")
            for l in hit[:a.tail]:
                print("       " + l[:300])
        print(f"     log 尾 {a.tail} 行（共 {len(lines)} 行）:")
        for l in lines[-a.tail:]:
            print("       " + l[:300])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
