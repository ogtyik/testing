"""tests/verify_walkforward.py — 出樣本回測框架自測（合成資料，免網路）。

覆盖：
  · evaluate()：進場＝次日開盤、出場＝horizon 後收盤、成本扣抵、MFE/MAE 方向、
    止損/目標先觸、未到期回 None（不造假事件）；
  · 端到端：合成 K 線目錄 → 跑 CLI → events.csv/summary.json/report.md 產出、
    欄位齊全、in/out-of-sample 分段標籤、兩次跑結果一致（決定性）。

用法：python tests/verify_walkforward.py
"""
from __future__ import annotations

import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "tools"))

import pandas as pd  # noqa: E402

import walkforward as W  # noqa: E402

FAILS: list[str] = []
N = [0]


def check(name: str, cond, extra=""):
    N[0] += 1
    if not cond:
        FAILS.append(f"{name}｜{extra}")


def mk_df(n=120, start=10.0, step=0.05):
    dates = pd.bdate_range("2025-01-01", periods=n)
    c = [start + step * i for i in range(n)]
    return pd.DataFrame({"Open": c, "High": [x * 1.02 for x in c],
                         "Low": [x * 0.98 for x in c], "Close": c,
                         "Volume": [1_000_000] * n,
                         "AdjClose": c}, index=dates)


def t_evaluate():
    df = mk_df(80)
    h = {"direction": "做多", "levels": {"stop": df["Close"].iloc[10] * 0.95,
                                         "target": df["Close"].iloc[10] * 1.06}}
    ev = W.evaluate(df, 10, h, 20, 0.0)
    check("已到期有事件", ev is not None, ev)
    check("進場為次日開盤", abs(ev["entry"] - df["Open"].iloc[11]) < 1e-9, ev)
    exp = (df["Close"].iloc[31] / df["Open"].iloc[11] - 1) * 100
    check("報酬＝出場收盤/進場開盤", abs(ev["ret"] - exp) < 0.01, (ev, exp))
    check("MFE>0>MAE", ev["mfe"] > 0 > ev["mae"], ev)
    check("先到目標", ev["target_first"] is True and ev["stop_first"] is False, ev)
    evc = W.evaluate(df, 10, h, 20, 25.0)
    check("成本雙邊扣抵", abs((ev["ret"] - evc["ret"]) - 0.5) < 1e-6, (ev["ret"], evc["ret"]))
    check("未到期回 None", W.evaluate(df, 70, h, 20, 0.0) is None)
    hs = dict(h, direction="做空")
    evs = W.evaluate(df, 10, hs, 20, 0.0)
    check("做空報酬為負（一路上漲）", evs["ret"] < 0, evs)


def write_klines(dirpath: str):
    os.makedirs(dirpath, exist_ok=True)
    for k, sym in enumerate(["AAA", "BBB", "CCC"]):
        df = mk_df(150, 10.0 + k, 0.06)
        # 造一段回調 → 讓 pullback/momentum 之類有機會出信號（不保證）
        for i in range(60, 66):
            df.iloc[i, df.columns.get_loc("Close")] *= 0.97
        kl = {"symbol": sym, "dates": [str(x)[:10] for x in df.index],
              "o": df["Open"].round(4).tolist(), "h": df["High"].round(4).tolist(),
              "l": df["Low"].round(4).tolist(), "c": df["Close"].round(4).tolist(),
              "v": [1_000_000] * len(df), "ma200": [None] * len(df)}
        json.dump(kl, open(os.path.join(dirpath, sym + ".json"), "w", encoding="utf-8"))


def run_cli(src: str, out: str) -> None:
    cmd = [sys.executable, os.path.join(REPO, "tools", "walkforward.py"),
           "--source", src, "--scanners", "all", "--step", "15", "--horizon", "5",
           "--holdout-from", "2025-04-01", "--max-symbols", "3", "--out", out]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        FAILS.append(f"CLI 失敗：{p.stdout[-400:]} {p.stderr[-800:]}")


def t_e2e(tmp):
    src = os.path.join(tmp, "src")
    write_klines(src)
    out = os.path.join(tmp, "out")
    run_cli(src, out)
    for f in ("events.csv", "summary.json", "report.md"):
        check(f"產出 {f}", os.path.exists(os.path.join(out, f)))
    if not os.path.exists(os.path.join(out, "events.csv")):
        return
    rows = list(csv.DictReader(open(os.path.join(out, "events.csv"), encoding="utf-8")))
    cols = {"symbol", "scanner", "pattern", "direction", "signal_date", "ret",
            "mfe", "mae", "split", "entry_date", "exit_date"}
    if rows:
        check("events.csv 欄位齊全", cols <= set(rows[0]), set(rows[0]))
        check("split 只有兩種合法值", {r["split"] for r in rows} <= {"in_sample", "out_of_sample"},
              {r["split"] for r in rows})
    sm = json.load(open(os.path.join(out, "summary.json"), encoding="utf-8"))
    check("summary 有 meta/overall", "meta" in sm and "overall" in sm, list(sm))
    check("meta 記錄 caveat", "倖存者偏差" in sm["meta"].get("caveat", ""), sm["meta"].get("caveat"))
    # 決定性：再跑一次，CSV 應完全相同
    out2 = os.path.join(tmp, "out2")
    run_cli(src, out2)
    a = open(os.path.join(out, "events.csv"), "rb").read()
    b = open(os.path.join(out2, "events.csv"), "rb").read()
    check("兩次跑結果一致", a == b, (len(a), len(b)))


def main() -> int:
    t_evaluate()
    tmp = tempfile.mkdtemp(prefix="wf_test_")
    try:
        t_e2e(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"[verify_walkforward] {N[0]} checks, {len(FAILS)} failed")
    for f in FAILS:
        print("  [FAIL]", f)
    print("ALL PASS" if not FAILS else "FAILED")
    return 0 if not FAILS else 1


if __name__ == "__main__":
    raise SystemExit(main())
