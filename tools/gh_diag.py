"""gh_diag — 對 GitHub 倉庫做只讀診斷 + 一次真正的 dispatch，把 GitHub 的原始錯誤訊息打出來。

Actions UI 的「Workflow could not be run」是套殼訊息，REST API 會回實際原因
（workflow 檔無效 / 分支上沒有該 workflow / Actions 被關 / 分鐘數用完 / 權限不足）。

用法（PowerShell，先設好 token，不要貼到對話裡）：
    $env:GH_PAT = "github_pat_..."
    python tools/gh_diag.py                 # 倉庫預設 ogtyik/us-all-scanner
    python tools/gh_diag.py --owner ogtyik --repo us-all-scanner --ref main --dispatch

--dispatch 才會真的打一次 POST（成功的話 run 會開始跑）；不帶 --dispatch 全部唯讀。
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
API = "https://api.github.com"


def req(method: str, path: str, tok: str, body=None):
    url = path if path.startswith("http") else API + path
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(url, data=data, method=method)
    if tok:
        r.add_header("Authorization", f"Bearer {tok}")
    r.add_header("Accept", "application/vnd.github+json")
    r.add_header("X-GitHub-Api-Version", "2022-11-28")
    if data:
        r.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            raw = resp.read().decode("utf-8", "replace")
            return resp.status, (json.loads(raw) if raw.strip() else {})
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {"message": raw[:400]}
    except Exception as e:  # noqa: BLE001
        return -1, {"message": f"{type(e).__name__}: {e}"}


def show(tag: str, status: int, obj, pick=None):
    if status == 200:
        print(f"[{tag}] HTTP {status} OK " + (pick(obj) if pick else ""))
    else:
        msg = obj.get("message") if isinstance(obj, dict) else obj
        print(f"[{tag}] HTTP {status}  {msg}")
        if isinstance(obj, dict) and obj.get("errors"):
            for er in obj["errors"]:
                print(f"        errors: {json.dumps(er, ensure_ascii=False)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--owner", default="ogtyik")
    ap.add_argument("--repo", default="us-all-scanner")
    ap.add_argument("--ref", default="main")
    ap.add_argument("--wf", default="scan.yml")
    ap.add_argument("--dispatch", action="store_true")
    ap.add_argument("--bare", action="store_true", help="dispatch 不帶 inputs，全用 workflow 預設值")
    ap.add_argument("--run-mode", default="full")
    ap.add_argument("--shards", type=int, default=4)
    ap.add_argument("--pages", default="repo", choices=["off", "repo", "self"],
                    help="publish_pages input（repo=推到 public 倉）")
    ap.add_argument("--post-discord", default="on", choices=["off", "on"])
    ap.add_argument("--build-standalone", default="off", choices=["off", "on"])
    a = ap.parse_args()
    tok = _tok_from_env()
    if not tok:
        print("警告：沒偵測到 $env:GH_PAT，改以匿名唯讀跑（私倉會 404，只驗腳本本身可用）\n")
    o, r, wf, ref = a.owner, a.repo, a.wf, a.ref
    print(f"目標 {o}/{r}  dispatch ref={ref}  workflow={wf}\n")

    st, repo = req("GET", f"/repos/{o}/{r}", tok)
    show("1 倉庫存在/可見", st, repo, lambda x: (f"private={x.get('private')} "
         f"default_branch={x.get('default_branch')} has_pages={x.get('has_pages')}"))

    st, br = req("GET", f"/repos/{o}/{r}/branches?per_page=100", tok)
    show("2 分支清單", st, br, lambda x: "branches=" + ",".join(b["name"] for b in x))

    st, cf = req("GET", f"/repos/{o}/{r}/contents/.github/workflows/{wf}?ref={ref}", tok)
    if st == 200:
        txt = base64.b64decode(cf["content"]).decode("utf-8", "replace")
        line = next((l.strip() for l in txt.splitlines() if "page" in l and "url" in l.lower()), "?")
        sha = cf.get("sha", "")
        print(f"[3 {ref} 上的 {wf}] 存在，commit sha={sha}\n        關鍵行: {line}")
        if "page-url" in txt:
            print("        ↑ 這是舊的壞寫法（連字號會被當成減號），代表修正沒進到這個分支")
    else:
        show(f"3 {ref} 上的 {wf}", st, cf)

    st, cm = req("GET", f"/repos/{o}/{r}/commits?sha={ref}&per_page=3", tok)
    show("4 該分支最近 commit", st, cm, lambda x: " | ".join(f"{c['sha'][:7]} {c['commit']['message'].splitlines()[0]}" for c in x))

    st, perm = req("GET", f"/repos/{o}/{r}/actions/permissions", tok)
    show("5 Actions 是否允許", st, perm, lambda x: f"enabled={x.get('enabled')} allowed={x.get('allowed_actions')} sha_pinned={x.get('sha_pinned_repository')}")

    st, wfs = req("GET", f"/repos/{o}/{r}/actions/workflows", tok)
    show("6 workflow 註冊狀態", st, wfs, lambda x: " | ".join(
        f"{w['path']} state={w['state']} " for w in x.get("workflows", [])))

    st, runs = req("GET", f"/repos/{o}/{r}/actions/runs?per_page=3", tok)
    show("7 最近 run", st, runs, lambda x: f"total={x.get('total_count')} " + " | ".join(
        f"{w['name']}#{w['run_number']} {w['status']}/{w.get('conclusion')} head={w['head_branch']}"
        for w in x.get("workflow_runs", [])))

    st, bill = req("GET", "/user/settings/billing/actions", tok)
    show("8 免費方案的 Actions 分鐘數", st, bill, lambda x: f"used={x.get('total')} / included={x.get('included')}，"
         f"max={x.get('max_concurrent_jobs')}")
    if st != 200:
        st, bill2 = req("GET", "/users/" + o + "/settings/billing/actions", tok)
        show("8b 同上（他帳號）", st, bill2, lambda x: f"used={x.get('total')} / included={x.get('included')}")

    disp = None
    if a.dispatch:
        body = {"ref": ref}
        if not a.bare:
            # GitHub 規定 workflow_dispatch 的 inputs 值必須是字串（型別由 workflow 檔的 type 決定）
            body["inputs"] = {"run_mode": a.run_mode, "universe_shards": str(a.shards),
                              "worker_concurrency": "3", "stage2_period": "2y",
                              "post_discord": a.post_discord,
                              "build_standalone": a.build_standalone,
                              "publish_pages": a.pages}
        st, res = req("POST", f"/repos/{o}/{r}/actions/workflows/{wf}/dispatches", tok, body)
        show(f"9 實際 dispatch（{'不帶 inputs' if a.bare else a.run_mode + f'×{a.shards} shards'}）", st, res)
        disp = st
        if st in (200, 204):
            print("   → dispatch 已被接受，等 5–20 秒後重跑本腳本第 7 項就會看到 run")
    return 0 if disp in (200, 204) or disp is None else 1


if __name__ == "__main__":
    raise SystemExit(main())
