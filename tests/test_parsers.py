# -*- coding: utf-8 -*-
"""解析函数单元测试：用固定字符串断言字段映射，防「字段错位」这类最贵的 bug 回归。

运行：python tests/test_parsers.py（无第三方依赖，标准库即可）
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from briefing import sources  # noqa: E402

FAILED = 0


def check(name, cond):
    global FAILED
    if cond:
        print(f"  ✓ {name}")
    else:
        FAILED += 1
        print(f"  ✗ {name}")


print("== parse_a_share（新浪 A 股：名称,今开,昨收,现价,最高,最低,买一,卖一,...）==")
raw_a = ("上证指数,3714.4760,3713.0277,3661.6902,3714.4760,3656.4354,"
         "0,0,289287385,463515481925,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,"
         "2026-10-22,13:24:50,00,")
p = sources.parse_a_share(raw_a)
check("last=现价 f[3]", p and p["last"] == 3661.6902)
check("prev_close=昨收 f[2]", p and p["prev_close"] == 3713.0277)
check("high=最高 f[4]", p and p["high"] == 3714.4760)
check("low=最低 f[5]", p and p["low"] == 3656.4354)
check("pct 计算正确", p and abs(p["pct"] - ((3661.6902 / 3713.0277 - 1) * 100)) < 0.01)
check("空串返回 None", sources.parse_a_share("") is None)

print("== parse_fx（新浪外汇：时间,买价,卖价,昨收,昨结,最高,最低,开盘,中间价,名称,...）==")
raw_fx = ("13:24:44,7.845800,7.845900,7.846900,28,7.846600,7.847500,7.844700,7.845800,"
          "美元兑港元即期汇率,-0.010000,-0.001100,0.0003568,,7.849100,7.781500,,2026-10-22")
fx = sources.parse_fx(raw_fx)
check("last=中间价 f[8]（非买价 f[1]）", fx and fx["last"] == 7.845800)
check("bid=买价 f[1]", fx and fx["bid"] == 7.845800)
check("ask=卖价 f[2]", fx and fx["ask"] == 7.845900)
check("name=名称 f[9]（非 f[-1] 日期）", fx and fx["name"] == "美元兑港元即期汇率")
check("prev_close=昨收 f[3]", fx and fx["prev_close"] == 7.846900)

print("== parse_hf（新浪期货：现价,...,最高,最低,时间,昨收,今开,...,日期,名称）==")
raw_hf = ("22951.480,,22950.000,22969.000,23747.000,22934.000,13:21:28,23657.000,23650.000,"
          "14407,17,10,2026-10-22,恒生指数期货,446")
hf = sources.parse_hf(raw_hf)
check("last=现价 f[0]", hf and hf["last"] == 22951.480)
check("prev=昨收 f[7]", hf and hf["prev"] == 23657.000)
check("open=今开 f[8]", hf and hf["open"] == 23650.000)
check("high/low=f[4]/f[5]", hf and hf["high"] == 23747.000 and hf["low"] == 22934.000)
check("time=f[6] date=f[12]", hf and hf["time"] == "13:21:28" and hf["date"] == "2026-10-22")

print("== parse_gb（新浪美股：名称,现价,涨跌幅,时间,涨跌额,今开,最高,最低,...）==")
raw_gb = "腾讯控股(ADR),52.00,0.95,16:00:00,0.49,51.60,52.10,51.50,55.00,50.00,123456"
g = sources.parse_gb(raw_gb)
check("gb last/pct/change", g and g["last"] == 52.00 and g["pct"] == 0.95 and g["change"] == 0.49)
check("gb open/high/low", g and g["open"] == 51.60 and g["high"] == 52.10 and g["low"] == 51.50)

print("== parse_rt_hk（新浪港股：英文名,名称,今开,昨收,最高,最低,现价,涨跌额,涨跌幅,...）==")
raw_hk = "TENCENT,腾讯控股,410.000,409.500,412.000,408.000,411.200,1.700,0.42,,,,123456789,987654321"
hk = sources.parse_rt_hk(raw_hk)
check("rt_hk last=现价 f[6]", hk and hk["last"] == 411.200)
check("rt_hk prev_close=昨收 f[3]", hk and hk["prev_close"] == 409.500)
check("rt_hk pct=涨跌幅 f[8]", hk and hk["pct"] == 0.42)

print()
if FAILED:
    print(f"✗ {FAILED} 项失败")
    sys.exit(1)
print("全部解析测试通过")
