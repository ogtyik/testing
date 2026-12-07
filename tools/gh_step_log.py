"""gh_step_log — 抓某次 run 裡指定步驟（或整個 job）的 log 片段。

用法: $env:GH_PAT=(Get-Content token.txt -Raw).Trim()
      python tools/gh_step_log.py --owner ogtyik --repo testing --run-id 46454776812 --grep discord
"""
from __future__ import annotations

import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

import argparse
import json
import os
import re
import urllib.error
import urllib.request

API = "https://api.github.com"


def _tok_from_env() -> str:
    raw = os.environ.get("GH_PAT") or os.environ.get("GH_TOKEN") or ""
    for line in raw.replace("\ufeff", "").split():
        if line.lower().startswith(("ghp_", "github_pat_", "gho_", "ghu_", "ghs_")):
            return line
    return ""


def call(path: str, tok: str, raw: bool = False):
    r = urllib.request.Request(API + path)
    r.add_header("Authorization", f"Bearer {_tok_from_env()}")
    r.add_header("Accept", "application/vnd.github+json")
    try:
        with urllib.request.urlopen(r, timeout=180) as x:
            d = x.read()
            return x.status, (d if raw else json.loads(d.decode("utf-8", "replace") or "{}"))
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--owner", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--run-id", type=int, required=True)
    ap.add_argument("--grep", default="")
    ap.add_argument("--tail", type=int, default=15)
    a = ap.parse_args()
    if not _tok_from_env():
        print("沒 GH_PAT")
        return 2
    base = f"/repos/{a.owner}/{a.repo}"
    st, jd = call(f"{base}/actions/runs/{a.run_id}/jobs", "")
    print(f"jobs HTTP {st}")
    for j in jd.get("jobs", []):
        print(f"  job {j['name']}: {j['status']}/{j.get('conclusion')}")
        for s in j.get("steps", []):
            if a.grep and a.grep.lower() in s["name"].lower():
                print(f"    步驟 {s['name']}: {s['status']}/{s.get('conclusion')}")
        stt, log = call(f"{base}/actions/jobs/{j['id']}/logs", "", raw=True)
        print(f"    job log HTTP {stt}")
        if stt != 200:
            continue
        txt = log.decode("utf-8", "replace")
        lines = [re.sub(r"^\d{4}-\d{2}-\d{2}T[\d:.]+Z ", "", l).strip() for l in txt.splitlines()]
        pat = a.grep or "discord|webhook|skip|status=|連結"
        hits = [l for l in lines if re.search(pat, l, re.I)]
        for h in hits[-a.tail:]:
            print("      " + h[:220])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
