# -*- coding: utf-8 -*-
"""scripts/update_cn_names.py（港版）— 從騰訊 kline 回應的 qt 區塊抓港股中文簡稱。

為什不直接用 qt.gtimg.cn 報價主機：那台在本機偶爾 DNS 解析不到（實測 getaddrinfo failed），
而 kline 主機（web.ifzq / ifzq / proxy.finance.qq）穩定，且回包里就帶了即時報價 qt 區塊，
fields[1] 就是中文簡稱（例：hk00700 → 腾讯控股）。一次 count=1 的請求就能拿到。

輸出：data/universe/hk_names_cn.json  {symbol: 中文名}
combine.py 會讀它，看板的 name 欄優先顯示中文（並做簡→繁）。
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
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from core import hermes_core as hc  # noqa: E402


def name_from_kline(symbol: str) -> str:
    """count=1 的 kline 請求，回傳 qt 區塊裡的中文簡稱（拿不到回空字串）。"""
    code5 = hc.to_code5(symbol)
    if not code5:
        return ""
    for host in hc.TC_HOSTS:
        try:
            import json as _json
            payload = _json.loads(hc._http_get_keepalive(host, hc._tc_path(host, code5, 1, "qfq")))
            data = (payload.get("data") or {}).get(f"hk{code5}") or {}
            qt = (data.get("qt") or {}).get(f"hk{code5}") or []
            if len(qt) > 1 and str(qt[1]).strip():
                return str(qt[1]).strip()
        except Exception:
            continue
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--universe-dir", default="data/universe")
    ap.add_argument("--out", default="data/universe/hk_names_cn.json")
    ap.add_argument("--only-liquid", action="store_true", help="只抓 stage1 名冊裡的代號（快很多）")
    ap.add_argument("--resume", action="store_true", help="已抓過的不重複抓")
    args = ap.parse_args()

    if args.only_liquid:
        lp = os.path.join(args.universe_dir, "liquid_symbols_stage1.json")
        syms = json.load(open(lp, encoding="utf-8")).get("liquid") or []
    else:
        syms = hc.load_universe_frame(args.universe_dir)["symbol"].tolist()

    out = {}
    if args.resume and os.path.exists(args.out):
        out = json.load(open(args.out, encoding="utf-8"))
    todo = [s for s in syms if s not in out]
    print(f"[names] 池 {len(syms)} 檔｜待抓 {len(todo)} 檔", flush=True)
    for i, s in enumerate(todo, 1):
        nm = name_from_kline(s)
        if nm:
            out[s] = nm
        if i % 200 == 0:
            print(f"  {i}/{len(todo)}，已拿到 {len(out)}", flush=True)
            with open(args.out, "w", encoding="utf-8") as fh:
                json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
    print(f"[names] 完成：{len(out)}/{len(syms)} 檔有中文名 → {args.out}")


if __name__ == "__main__":
    main()
