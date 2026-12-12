# -*- coding: utf-8 -*-
"""
L4 延續性：判斷這個輪動是「正在形成」還是「已經走完」。

三組證據
  1. 多窗口一致性：5 / 20 / 60 日超額是否同向。三個都同向＝結構性；只有 5 日正＝短線噪音。
  2. 排名動能：20 日超額的排名，與 5 個交易日前相比是在升還在掉。
  3. 價格 × 資金四象限：超額方向 與 20 日淨申贖方向 的組合。
       漲＋流入：資金追價，趨勢最健康
       漲＋流出：獲利了結，漲勢缺支撐
       跌＋流入：越跌越買，可能有承接方
       跌＋流出：撤離，同向確認

刻意不做的事
  不合成一個 0–100 的「延續分」。權重怎麼定都是主觀的，且會讓使用者誤以為那是機率。
  這裡只給可驗證的分類標籤與原始數字，判斷留給人。

輸出
  out/persistence.json
"""
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_universe  # noqa: E402

QUADRANT = {
    (True, True): ("漲＋流入", "資金追價，趨勢最健康"),
    (True, False): ("漲＋流出", "獲利了結，漲勢缺支撐"),
    (False, True): ("跌＋流入", "越跌越買，可能有承接方"),
    (False, False): ("跌＋流出", "撤離，同向確認"),
}


def label_consistency(signs):
    """窗口數不固定：預設 3 個（5/20/60），WINDOWS 覆寫成 2 個或 4 個也要說得準。"""
    n = len(signs)
    if n == 0:
        return "資料不足", "n/a"
    pos = sum(1 for s in signs if s > 0)
    neg = sum(1 for s in signs if s < 0)
    cn = {2: "兩", 3: "三", 4: "四"}.get(n, str(n))
    if pos == n:
        return f"{cn}窗口全正", "結構性強勢"
    if neg == n:
        return f"{cn}窗口全負", "結構性弱勢"
    if n == 3 and pos == 2:
        return "二正一負", "中期偏強、有分歧"
    if n == 3 and neg == 2:
        return "二負一正", "中期偏弱、有分歧"
    if n == 2:
        return "一正一負", "兩個窗口互相矛盾"
    return f"{pos}正{neg}負", "方向分歧"


def main():
    outdir = os.environ.get("OUT_DIR", "out")
    u = load_universe()
    with open(os.path.join(outdir, "attribution.json"), encoding="utf-8") as f:
        attr = json.load(f)
    flow = {}
    try:
        with open(os.path.join(outdir, "etf_flow.json"), encoding="utf-8") as f:
            for r in json.load(f)["rows"]:
                flow[r["ticker"]] = r
    except (OSError, ValueError):
        pass

    wins = sorted(int(k) for k in attr["windows"])
    rows = []
    for t, meta in u["sectors"].items():
        rec = {"ticker": t, "name": meta["name"], "windows": {}, "signs": []}
        for n in wins:
            sec = next((s for s in attr["windows"][str(n)]["sectors"] if s["ticker"] == t), None)
            if not sec:
                continue
            rec["windows"][n] = {
                "excess_bp": sec["excess_bp"],
                "breadth_pct": sec["breadth_pct"],
                "effective_n": sec["effective_n"],
                "spread_bp": (sec.get("equal_weight") or {}).get("spread_bp"),
                "warn": sec["tracking_warn"],
            }
            # 0 超額不該算成弱：>= 0 記為正
            rec["signs"].append(1 if sec["excess_bp"] >= 0 else -1)

        if rec["signs"]:
            rec["consistency"], rec["read"] = label_consistency(rec["signs"])
        else:
            rec["consistency"], rec["read"] = "資料不足", "n/a"

        # 排名動能
        roll = attr.get("rolling_ex20", {}).get(t, [])
        if len(roll) >= 2:
            # 排名基準要統一：只跟「最後一天相同」的板塊比，各檔最後日期不同就不混排
            roll_all = attr.get("rolling_ex20", {})
            last_map = {k: (v[-1]["date"] if v else None) for k, v in roll_all.items()}
            dates_seen = [d for d in last_map.values() if d]
            common = max(dates_seen) if dates_seen else None
            same_day = {}
            for k, v in roll_all.items():
                if not v:
                    continue
                if v[-1]["date"] == common:
                    same_day[k] = v[-1]["ex_bp"]
            rec["rank_now"] = (sorted(same_day, key=lambda k: -same_day[k]).index(t) + 1
                               if t in same_day else None)
            rec["rank_basis_date"] = common
            rec["rank_pool"] = len(same_day)
            rec["ex20_5d_ago"] = roll[-6]["ex_bp"] if len(roll) >= 6 else roll[0]["ex_bp"]
            rec["ex20_now"] = roll[-1]["ex_bp"]
            rec["ex20_change_bp"] = round(rec["ex20_now"] - rec["ex20_5d_ago"], 1)
        # 價格 × 資金
        fl = flow.get(t)
        if fl and 20 in rec["windows"]:
            up = rec["windows"][20]["excess_bp"] > 0
            inflow = (fl.get("flow_20d") or 0) > 0
            tag, meaning = QUADRANT[(up, inflow)]
            rec["quadrant"] = {"tag": tag, "meaning": meaning,
                               "flow_20d": fl.get("flow_20d"),
                               "flow_20d_pct_aum": fl.get("flow_20d_pct_aum"),
                               "flow_z20": fl.get("flow_20d_z"),
                               "flow_streak": fl.get("flow_streak")}
        rows.append(rec)

    rows.sort(key=lambda r: -(r["windows"].get(20, {}).get("excess_bp") or -1e9))
    payload = {
        "layer": "L4",
        "as_of": attr["as_of"],
        "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sectors": rows,
        "method": "多窗口一致性 = 5/20/60 日超額同向數；排名動能比較 20 日超額與 5 個交易日前；"
                  "四象限 = 20 日超額方向 × 20 日淨申贖方向",
    }
    with open(os.path.join(outdir, "persistence.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"[L4] 延續性 | {len(rows)} 板塊")
    for r in rows:
        w20 = r["windows"].get(20, {})
        q = r.get("quadrant", {}).get("tag", "-")
        chg = r.get("ex20_change_bp")
        print(f"  {r['name']:<5s} 20日{w20.get('excess_bp', 0):>7.0f}bp  {r['consistency']:<8s} "
              f"{('排名動能 ' + format(chg, '+.0f') + 'bp') if chg is not None else '':<14s} {q}")
    return 0


if __name__ == "__main__":
    sys.exit(main())