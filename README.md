# 每日港股盘前简报（GitHub Actions 版 · v2）

把「每日港股盘前简报」放在 **GitHub 上部署、由 GitHub Actions 运行**（当前为手动触发 `Run workflow`）。

- **触发**：`Actions` → `Daily HK-US Stock Briefing` → `Run workflow`（可填 `briefing_date`、可只采集不调模型）
- **生成模型**：NVIDIA NIM `nvidia/nemotron-3-ultra-550b-a55b`（OpenAI 兼容接口，开启思考链）
- **语言**：简报全文（正文 / 图表 / 界面文案）為**繁體中文**
- **产物**：`output/<日期>/briefing.md`（正文 + 程序生成的数据表）、`briefing.html`（ECharts）、`data.json`（**本期采集快照**）、`health.json`（数据源健康）、`reasoning.md`（模型思考过程）

> 网络口径说明：本项目按 **GitHub Runner（境外）** 的运行条件设计。内地网络下 Yahoo（yfinance）、
> stockanalysis.com 常被限流或不可达，**本地跑不通不代表线上失败**；本地调试请用
> `USE_YF=0 USE_STOCKANALYSIS_AH=0 python main.py --collect-only`，或用 `scripts/probe_sources.py` 探字段。

---

## 一、v2 相对原版的改动（本轮只做 2–8，未加 cron）

| # | 改动 | 原来 | 现在 |
|---|---|---|---|
| 2 | **南向资金换主源** | `push2.kamt/get` 是「当日实时额度」口径，08:30 港股未开盘时只回吐占位值，且**从不返回上一交易日结算净额** → 连续多次运行 100% 缺失、`state` 历史为空 | 主源改东财 datacenter `RPT_MUTUAL_DEAL_HISTORY`（逐日、含已结算上一交易日；实测 002=港股通(滬)/004=港股通(深)/006=合計，**006 = 002 + 004 逐日精确成立**，金额单位＝百万元）；`kamt` 降级为当日盘中补充 |
| 3 | **时间戳纪律 + ADR 基准** | 实时源全部丢弃数据时刻（`raw_time: None`），ADR 折溢价基准取新浪 `prev_close`，其含义取决于新浪「新交易日切换」时点，可能锚到 T-2 收盘 | 所有源带 `as_of`（rt_hk `f[17]/f[18]`、gb_ `f[25]/f[26]`、hf_ 日期时间、东财 `f86`）；ADR 折算基准改用**腾讯日 K 的 `last_trade_date` 当日收盘**（口径确定），新浪值仅互证；新增「ADR 基准日 ≠ 恒指现货数据日」告警 |
| 4 | **补上 prompt 引用却没采的数据** | 模块 11 把「美股期貨轉跌」当触发条件但没数据；亚太指数取 yfinance 日线最后一根 → 08:30 时是**当日未收盘的 partial bar**（曾致 KOSPI +6.62% 这类异常值） | 新增 `us_futures`：新浪 `hf_ES/hf_NQ/hf_YM/hf_VX` + A50（近 24h 连续，**美股盘后方向代理**）；亚太/美元主源改东财 `push2`（带时间戳 + `session_state=已收盘/盘中未收盤`），yfinance 加 `_retry` 并**自动剔除未收盘 bar**，新浪 `int_nikkei` 为第三备份 |
| 5 | **美股盘后（after-hours）** | 无 | 三层：① **新浪 `gb_*` f[21]=盘后价 / f[22]=盘后涨跌% / f[23]=涨跌额 / f[24]=盘后时刻**（与模块 1 同一次请求，零额外成本；实测 AAPL 352.05/+0.90%、NVDA 210.09/−1.67%、AMZN 226.00/−7.30%，自算涨跌幅与字段完全吻合）② `stockanalysis.com`（`ep/ec/ecp/es/eu` 互证，价差 >0.5% 标 suspect）③ `yfinance` `prepost` 盘后分钟线兜底。**OTC ADR（TCEHY/MPNGY）实测无盘后字段** → 明确标注「無正式盤後時段」，改用 KWEB/FXI + 纳指期货 |
| 6 | **CCASS 真信号** | 只取前八大托管结构（静态快照），模型自己也只能说「無法判斷增減倉方向」 | 每日快照落 `state.ccass_prev`，次日按参与者 ID 差分 → `ccass_diff.moved`（增/减股数与百分比），**不增加任何 HTTP 请求** |
| 7 | **快照 + 防幻觉** | 只有模块存在性校验；正文数字全靠模型 | 每期落 `output/<date>/data.json`；新增 `--from-data` 用快照重跑（真正的回测/fixture 能力）；新增 `verify.verify_numbers()`：正文数字必须能在本期数据里找到依据（容差 ±0.8%，允许两数加减派生），可疑数字进顶部 banner 与 `health.json` |
| 8 | **预测回填** | 每天给开盘预测，从不验证 | 模型必须输出一行 `【預測】direction=…; gap_range=…; base_low=…; base_high=…; prob=…; key_signal=…`；次日自动用恒指日 K 回填（实际跳空 = 预测日开盘 − 上一交易日收盘），简报末尾输出**方向命中率 / 跳空区间命中率 / 全日区间命中率 / 平均绝对误差**（程序统计，非模型推演） |
| — | 数字表由程序渲染 | 表格由模型抄写（易错数字） | `render.build_tables()` 生成美股（含盘后）、ADR（正式盘 vs 盘后折溢价）、夜期基差、南向、板块、CCASS 差分六张表，**注入到对应模块标题下**；模型只写解读，注入失败则退到文末附录 |
| — | 杂项 | `requirements` 未 pin；CCASS 线程非 daemon（失败时仍被 join）；缺 key 时静默 `exit(2)`；`.env` 在 import 之后才加载（读不到）；连续缺数无人知晓 | pin 版本（yfinance 已实测 API 漂移）；CCASS 改 daemon 线程；`LLMConfigError` 也发 Discord 告警；`config.py` 内先加载 `.env`；`state.source_streak` 记录连续缺数，≥3 期自动 Discord 告警；新增 `--collect-only / --no-llm / --from-data / --date` 与 `scripts/probe_sources.py` |

**未做（按你的要求）**：没有给 workflow 加 `schedule:`（你手动跑）。只在 `workflow_dispatch` 上加了 `briefing_date` / `collect_only` 两个输入、把 `cancel-in-progress` 改成 `false`（手动重跑不会砍掉正在生成那次）、加了一个**不阻塞**的离线测试步骤。若要定时，见「六、可选：定时触发」。

---

## 二、效果（11 个模块）

1. 隔夜美股盘后分析（三大指数 + 板块 + **七巨头常规收盘价 + 盘后最新/涨跌幅** + ES/NQ/YM/VIX 期货）
2. 宏观与资产（2Y/10Y 美债、DXY、原油、黄金、VIX；VIX 现货缺时用 VIX 期货并标注口径）
3. ADR 盘前折价（**正式盘折溢价 vs 盘后折溢价**两列并排；OTC ADR 明确标注无盘后）
4. 夜期与期指（恒指期货、期现基差、数据时点）
5. 南向资金（**上一交易日已结算净额 + 逐日趋势**，不再是「暂缺」）
6. 权重板块速览（程序生成港股涨跌表）
7. 港股今日焦点（亚太/ A 股，含 `session_state` 已收盘/盘中标注）
8. CCASS 核心权重持仓变动（**两日快照差分的真实增/减仓**）
9. 牛熊证街货分布（比例、重货带、6 日趋势）
10. 关键支持/阻力位
11. 开盘预测总结 + **结构化预测行**（供次日回填）→ 文末**预测回填命中率**附录

HTML 图表：牛熊街货双向条形（牛蓝 `#2563EB`／熊红 `#DC2626`）、恒指/恒生科技近 8 日、**ADR 折溢价正式盘 vs 盘后**、**七巨头常规 vs 盘后涨跌幅**、**南向逐日净买入**。

## 三、部署到 GitHub（手动运行）

1. 把本目录推送到 GitHub 仓库。
2. Secret：`NVIDIA_API_KEY`（必填）、`DISCORD_WEBHOOK_URL`（可选）。
3. `Actions` → `Daily HK-US Stock Briefing` → `Run workflow`：
   - `briefing_date` 留空 = 今天；填日期 = 补跑（注意实时源只有当前行情，补跑请配合 `--from-data`）
   - `collect_only=yes` = 只采集落 `data.json`，不调模型（排障/零成本验证）
4. 成功后 `output/<日期>/`（md/html/data.json/health.json）与 `state/state.json` 提交回仓库。

## 四、本地运行

```bash
pip install -r requirements.txt
cp .env.example .env          # 填 NVIDIA_API_KEY
python main.py                        # 完整流程（采集→模型→渲染→推送）
python main.py --collect-only         # 只采集，落 output/<date>/data.json，不调模型
python main.py --no-llm               # 无 Key / 内地网络：验证采集 + 程序表格渲染
python main.py --from-data output/2026-10-30/data.json --no-llm   # 用快照重跑（回测/回归）
USE_YF=0 USE_STOCKANALYSIS_AH=0 python main.py --collect-only     # 内地网络建议这样跑
python scripts/probe_sources.py --now # 探字段：盘后/指数/南向在当前网络下是否可用
python tests/run_all.py               # 离线测试（解析/渲染/表格/南向/差分/预测/溯源）
```

## 五、数据源（全部免 API Key）

| 模块 | 主源 | 互证 / 备份 | 说明 |
|---|---|---|---|
| 美股指数/板块/权重股 | 新浪 `gb_*` | 腾讯 `usINX/usDJI/usIXIC` | 收市后 `f[1]`＝常规盘收盘价；`f[26]` 前收盘；`f[25]` 美东时刻 |
| **美股盘后 AH** | 新浪 `gb_*` **`f[21..24]`** | `stockanalysis.com`（`ep/ec/ecp/es`）、`yfinance` `prepost` 分钟线 | OTC ADR（TCEHY/MPNGY）无盘后字段，实测确认；指数无盘后 → 用期指 |
| **美股期指/VIX 期货/A50** | 新浪 `hf_ES/hf_NQ/hf_YM/hf_VX/hf_CHA50CFD` | — | 近 24h 连续，盘后与亚洲时段的方向代理 |
| 港股/ADR/汇率 | 新浪 `rt_hk*` / `gb_*` / `fx_*` | 腾讯日 K | rt_hk 的 `f[17]/f[18]` 为数据时点（v2 起解析） |
| ADR 折算基准 | 腾讯 `fqkline` 日 K（`last_trade_date` 当日收盘） | 新浪 `prev_close` 互证（偏离 >0.5% 记日志） | 避免「新浪会话切换」导致的 T-2 锚定错误 |
| 恒指期货（夜期） | 新浪 `hf_HSI` | yfinance `HSI=F` | OI 无确认的免费字段（`hf_` 尾部字段含义未证实），简报标注暂缺 |
| 2Y/10Y 美债 | FRED `fredgraph.csv`（重试×3） | yfinance `^TNX/^FVX/^IRX` | 2Y 无对应 yfinance 符号时暂缺 |
| VIX / DXY / 亚太指数 | 东财 `push2 stock/get`（`100.N225/100.KS11/100.SPX/100.NDX/100.DJIA/100.HSI/124.HSTECH/100.UDI`，带 `f86` 时间戳） | yfinance（**自动剔除未收盘 partial bar**）、新浪 `int_nikkei` | 每个指数附 `session_state`：`已收盘` / `盤中未收盤` |
| A 股指数 | 新浪 `sh000001` 等 | — | 字段与 rt_hk 不同，走独立 `parse_a_share` |
| **南向资金** | 东财 datacenter `RPT_MUTUAL_DEAL_HISTORY` | `push2 kamt/get`（当日盘中）、`state.southbound_history` | 单位：百万元 → 亿元；001/003/005（北向）净买额已停止披露，为 null |
| 恒指/恒生科技/港股个股日 K | 腾讯 `fqkline` | yfinance | v2 起过滤 `date > last_trade_date` 的 partial bar |
| CCASS | 港交所 `searchsdw.aspx`（ASP.NET 表单） | — | v2：快照落 `state`，次日差分（`sortBy=shareholding`，非变动排序） |
| 牛熊街货 | 恒生 `cbbcBandChart` JSON | — | v2 额外取 `d1..d6` 做 6 日趋势与重货带 |

## 六、可选：定时触发（当前未启用）

需要每天自动跑时，把这段加到 `.github/workflows/daily-briefing.yml` 的 `on:` 下：

```yaml
  schedule:
    - cron: '30 0 * * 1-5'   # 00:30 UTC = 08:30 北京；夏令时下=美股 20:30 ET（盘后收市后 30 分钟）
    - cron: '10 1 * * 1-5'   # 冬令时窗口：01:10 UTC = 09:10 北京（美股盘后 20:00 ET 已收，仍早于港股 09:30 开盘）
```

- GitHub cron 不认 DST，两条都会触发 → 需要在 `main.py` 里加「按当前美东时点跳过不属于本窗口那次」的守卫。
- GitHub 的两个坑：非默认分支不触发；私有/fork 仓库 60 天无活动会静默停用 cron（`Actions` 页确认未被 Disabled）。

## 七、自定义

- 覆盖股票 / ADR 折算比 / AH 名单 / OTC 例外：`briefing/config.py`（`HK_CORE`、`ADR_MAP`、`US_MEGACAP`、`AH_SYMBOLS_SINA`、`AH_NO_AH_MAP`、`CCASS_WATCH`）
- 数据源开关：`USE_YF / USE_YF_AFTERHOURS / USE_STOCKANALYSIS_AH / USE_EM_INDEX / USE_YF_PRIMARY_ASIA`
- 提示词与模块结构：`briefing/prompt.py`；程序表格：`briefing/render.build_tables()`
- 图表配色：`briefing/config.py` 的 `CHART_STYLE`（保持牛蓝/熊红约定）

## 八、已知限制

- **CCASS**：免费表单不稳定，总超时 120s；差分需要**连续两期**快照（首次运行只有静态结构）。
- **CCASS 排序字段**：目前按持股比例排序取前 10，若参与者掉出前十则差分看不到（要覆盖全部变动需分页或换排序，待实测）。
- **OTC ADR 无盘后**：腾讯(48.60)、美团 ADR 属粉单 OTC，无正式盘后时段；模块 3 对应行明确标注，不用「数据缺失」误导。
- **南向单位**：东财 datacenter 金额单位经自证为**百万元**（006=002+004 逐日成立），币种（人民币/港元）仍需按东财页面再核一次；`config.EM_MUTUAL_UNIT_TO_YI` 一处可调。
- **恒指 OI**：新浪 `hf_` 尾部字段（f[10]/f[11]/f[14]）含义未确认，不敢当持仓量用，标注暂缺。
- **新闻/财报事件**：仍未接入。已实测 `api.nasdaq.com/api/calendar/earnings?date=YYYY-MM-DD` 免 key 可用（含 EPS 预期、市值、时段），可作为下一步的事件面数据源。
- **补跑**：新浪/东财/腾讯均为实时接口，`BRIEFING_DATE` 补跑取到的是「当前」行情；真正的历史重跑请用 `--from-data output/<date>/data.json`。
- **思考链**：单次运行（含采集）通常 1~4 分钟；Actions 超时上限 30 分钟。

## 九、目录结构

```
├── .github/workflows/daily-briefing.yml   # 手动触发（含 briefing_date / collect_only 输入）
├── main.py                                # 入口（--collect-only / --no-llm / --from-data / --date）
├── briefing/
│   ├── config.py                          # 代码/折算/盘后名单/OTC 例外/数据源开关/收盘时刻表
│   ├── sources.py                         # 采集：含 AH 三层、期指、南向历史、CCASS 差分、partial bar 防护
│   ├── prompt.py                          # 11 模块 + 结构化【預測】行
│   ├── render.py                          # 程序生成 6 张表 + 注入 + 5 张 ECharts
│   ├── predict.py                         # 预测落库 / 回填 / 命中率统计
│   ├── verify.py                          # 数字溯源（防幻觉）+ 数据时点串
│   ├── llm.py / notify.py                 # 模型客户端 / Discord（推送时剥离表格，附件保留）
├── scripts/probe_sources.py               # 数据源字段探针（--now / --at / --ah-window）
├── tests/                                 # test_parsers / test_render / test_sources / test_offline / run_all
├── output/<日期>/briefing.md|html|data.json|health.json|reasoning.md
├── state/state.json                       # 南向兜底、ccass_prev、predictions、source_streak
└── requirements.txt                       # 已 pin 版本
```

## 十、测试

```bash
python tests/run_all.py     # 4 个离线套件（解析/渲染/数据源 mock/表格+南向+差分+预测+溯源）
```

## 十一、免责声明

市场数据来自第三方公开接口，简报内容由大模型自动生成，仅供研究参考，**不构成任何投资建议**。
