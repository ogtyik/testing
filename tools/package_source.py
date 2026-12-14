r"""package_source — 打「純淨源碼檔」：只裝 git 追蹤的檔案，絕不覆蓋舊包。

用法:
  python tools/package_source.py                 # → ..\us-all-scanner-source-YYYYMMDD.zip（已存在則加 -2、-3）
  python tools/package_source.py --dest D:\out --name my包 --allow-dirty

規則:
  * 檔案清單來自 `git ls-files`（含子目錄），所以 _scratch/、output/、site/、__pycache__、
    *.png、.gh_pat 這類髒東西不會混進去——它們本来也不在版本控制裡。
  * 若工作區有未提交修改，預設中止（避免包裡是半成品）；要硬打就用 --allow-dirty。
  * 輸出 zip 內頂層是 `us-all-scanner/`，解壓即是一個可直接跑的資料夾。
"""
from __future__ import annotations

import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

import argparse
import datetime as dt
import os
import subprocess
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREFIX = os.path.basename(ROOT)


def git(*args, **kw):
    p = subprocess.run(("git",) + args, cwd=ROOT, capture_output=True,
                       text=True, encoding="utf-8", errors="replace", **kw)
    if p.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} 失敗: {(p.stderr or p.stdout or '').strip()}")
    return (p.stdout or "").strip()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest", default=os.path.dirname(ROOT), help="輸出目錄（預設倉庫上一層）")
    ap.add_argument("--name", default=f"{PREFIX}-source-{dt.date.today():%Y%m%d}")
    ap.add_argument("--allow-dirty", action="store_true", help="有未提交修改也照打")
    a = ap.parse_args()

    if not a.allow_dirty:
        dirty = git("status", "--porcelain")
        if dirty:
            print("工作區有未提交修改，先 commit 再打包（或加 --allow-dirty）：")
            for line in dirty.splitlines()[:20]:
                print("   ", line)
            return 1

    files = [f.replace("\\", "/") for f in git("ls-files").splitlines() if f.strip()]
    missing = [f for f in files if not os.path.isfile(os.path.join(ROOT, f))]
    if missing:
        print("追蹤但檔案不存在（先補齊）:", ", ".join(missing[:10]))
        return 1

    out = os.path.join(a.dest, a.name + ".zip")
    n = 1
    while os.path.exists(out):          # 絕不覆蓋舊包
        out = os.path.join(a.dest, f"{a.name}-{n}.zip")
        n += 1

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in files:
            z.write(os.path.join(ROOT, f), f"{PREFIX}/{f}")

    size = os.path.getsize(out)
    print(f"打包完成: {out}")
    print(f"   {len(files)} 個檔案，{size/1024/1024:.2f} MB，頂層 {PREFIX}/")
    bad = [k for k in zipfile.ZipFile(out).namelist()
           if "_scratch" in k or k.endswith((".png", ".pyc")) or "/output/" in k or "/site/" in k]
    print("   殘留檢查:", "乾淨" if not bad else "有問題 " + ", ".join(bad[:5]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
