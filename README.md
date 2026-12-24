# 每日港股盘前简报（GitHub Actions 版 · v3（含 v2 改动））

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

**未做（按你的要求）**：没有给 workflow 加 `schedule:`（你手动跑）。只在 `workflow_dispatch` 上加了 `briefing_date` / `collect_only` 两个输入、把 `cancel-in-progress` 改成 `false`（手动重跑不会砍掉正在生成那次）、加了一个**不阻塞**的离线测试步骤。若要定时，见「六、定时触发（cron-job.org）」。

---

## 一·2、v3 本轮新增（针对 10-30 那次线上扫描结果 + 开盘预测缺反转情景）

那次运行（run 41021110955，10-30 07:36 UTC 触发）体检结论：**11 个模块全部有数、南向/盘后/期指/CCASS 全部 ok、数字表格注入生效、【預測】行被成功解析入库**，只剩下面几件事：

| # | 问题（实测） | v3 修法 |
|---|---|---|
| 1 | **东财 push2 在 GitHub Runner 上被 WAF 拦**（连续返回非 JSON），8 个 secid × 重试 3 次 → 采集 295s；`collect_global_indices` 又因为 `em_cache={}` 为假再跑一遍 | `em_index_snapshot` 改「探测一次即置死」：首只 8s 超时、不重试，失败就把 `_EM_STATE["dead"]=True`，本次进程内其余调用直接返回空 → 亚太/美元走 yfinance（Runner 上可用）。新增离线测试断言「只探一次」 |
| 2 | **FRED 在 Runner 上读超时**（3×30s≈90s）→ 2Y 直接缺 | 超时降到 20s、重试 2 次；失败即用 yfinance 的 `^TNX/^FVX/^IRX`（10Y/5Y/13W）并明确标注「2Y 無對應符號，暫缺」 |
| 3 | **数字溯源误报 4 条**（`8679/7469/6188/9378`）——模型引的其实是牛熊六日街货的真值，但恒生接口把数值当**字符串**返回，池子里没有 | `verify._iter_numbers` 现在收录数值字符串（排除前导零代码、年份/日期/时间串）；`collect_cbbc_street` 同时把 `history` 转成 float |
| 4 | **恒生街货 6 日序列方向风险**：接口 `sumBull[0]=最新`，模型这次恰好读对，但极易读反 | `collect_cbbc_street` 统一输出 `history{order:"舊→新", dates, bull, bear}`，prompt 写明只能按该顺序描述趋势；HTML 新增六日街货折线 |
| 5 | **触发时刻漂移**：cron-job.org 这次在 15:36（恒指盘中）触发，简报却按「盘前」写；预测被存成「对 10-30 开盘的预测」，回填会拿已发生的开盘去验证 | 新增 `briefing/timing.py`：判定 `hk_phase`（pre_open/intraday/post_close/non_session）、`target_date`（预测与回填对应的交易日）、`ah_status`（settled/live/stale/pre_session）。标题与时窗说明自动改写；`main.py` 用 `target_date` 存预测；`--from-data` 复跑旧快照时用快照里的 `collected_at_utc` 判时窗 |
| 6 | **开盘预测只有多空两条**（缺高開低走／低開高走） | 新增 `briefing/derived.py`：程序算出「开盘方向票 vs 日内走向票」两组证据 + 反转共振计分（0-4）+ 反转线索，并生成**四条路径证据骨架表**注入模块 11；模型必须对四路径各给概率/触发/确认/失效条件。【預測】行新增 `intraday=`（四路径）与 `reversal_prob=`；回填按「跳空方向 + 收盤 vs 開盤」判定实际路径，统计**路径命中率、实际反转比例、反转概率 Brier 分数** |
| 7 | 板块行盘后被写成「見盤後個股表」（其实 XLK 等有 `after_hours`）；期指行的「含盤後/亞洲時段」挤在盘后列；时间没写时区 | 板块行直接显示自身盘后价/涨跌幅；期指行改为「連續報價」并标注（北京時間）；`parse_hf` 名称字段取 `f[13]`（原来取 `f[-1]` 会解析成数字） |
| 8 | TCEHY/MPNGY 只靠 ADR 模块标注无盘后，盘后聚合表里没有它们，无法自动发现「哪天开始有盘后」 | `AH_SYMBOLS_SINA` 加入 `gb_tcehy/gb_mpngy`（同一次请求，零成本）→ 有盘后会带上，无盘后按 `no_ah_reason` 显示 |
| 9 | **新浪 `gb_` 的「盘后」字段（f[21..24]）在美股盘前时段会被盘前报价占用**（实测 18:28/18:40 北京采集 = ET 06:28/06:40，23 条全是 pre-market 值） | 新增 `_gb_session_window()`：按时间戳把这一层归到 `after_hours` / `pre_market` / `regular`；`us_afterhours.window_mix` 汇总，表格下方自动加「这是盘前不是盘后」的警示，`derived` 里改为不计入「常规盘 vs 盘后」背离分（但提示它对下一交易日开盘时点更贴近） |
| 10 | **整体断网时程序会崩**（`_validate_data` 里 `.get("spx", {})` 遇到值为 None 的键 → `AttributeError`，实测 18:22 本地 DNS 全挂时整个运行失败） | `_validate_data` 全部改 `or {}` / `or []` 兜底并包 try/except；新增 `core_data_ok()`：五组核心数据不足两组时**不发布空简报**，写快照 + Discord 告警 + `exit 3` |
| 11 | 仓库 `state.json` 里 10-30 那条 v2 预测是 15:36 盘中写的，照常回填会污染命中率 | `predict.backfill()` 只回填带 `run_phase` 的记录；v2 遗留记录自动标 `skipped_reason` 并排除出统计（数据不删，只是不参与） |
| 12 | 数字溯源的 4 条误报之外，正文里模型把「期貨 23312 vs 現貨 22959」说成「升水 353 點」（其实那是盘中对昨收，不是基差） | 时窗判定 + `basis_suspect` 进 `derived` 线索（「基差為盤中口徑，本期不用它判斷隔夜指向」），模块 4 表格明确写出期貨/現貨各自的数据时点，模型不再有自由发挥空间 |
| 13 | **v3 自己引入的崩溃**（19:03 那次 run：`collect 138.5s` 全部 ok，却在 `predict.review_markdown` 挂掉 → `TypeError: unsupported format string passed to NoneType.__format__`，整份简报没生成，`{p.get('actual_gap'):+.0f}` 格式化 None）| 原因就在第 11 行的迁移保护：被标 `evaluated=True` 但没有 `actual_gap` 的遗留记录进入了表格。现在 `stats/review_markdown` 只吃 `_scored()`（有 actual_gap 的），遗留记录在附录里以「另有 N 條不参与統計：原因」说明；另外把「回填/统计」「数字溯源」「预测解析」三处都包了 try/except（附录性质的功能不得带崩正文），并在进程级异常处理里补 `save_state`，避免崩溃丢掉 CCASS 基期与预测记录 |
| 14 | Runner 日志被 yfinance 内部 `Pandas4Warning` 刷 9 遍，淹没真正的 WARNING | `main.py` 里过滤 `inplace keyword` 与 yfinance 模块的 FutureWarning/DeprecationWarning，并把 `py.warnings` 日志级别提到 ERROR |



---

## 一·3、v3.2 本轮改动（针对 10-30 19:36 那次扫描 + 「少了盘整震荡」+ Discord 要发 HTML）

那次 run 41049197483 的结果整体是健康的：11 源全 ok、`afterhours_count=23`（含 TCEHY/MPNGY/板块 ETF）、
`window_mix={pre_market:23}` 正确识别出「这一轮的『盘后』字段其实是美股盘前报价」、
`timing=post_close → target_date=2026-11-02`、【預測】行带上了 `intraday/reversal_prob`、
数字溯源只剩 1 条可疑（说明上一版的数值字符串修复生效）、采集 101.8s。本轮修的是它暴露出来的新问题：

| # | 问题（实测） | v3.2 修法 |
|---|---|---|
| 1 | **19:36（收市后）触发时，`last_trading_date` 仍回落到 10-29**：日 K 已有 10-30 完整 bar，但旧逻辑只在 `ld < d` 时采用 → ① 当日 K 线被 partial-bar 防护当「未完成」丢掉（均线/振幅/量能少一天）② ADR 折算基准与「上一交易日」整体错后一天（阿里用 96.1 而不是当日收 97.05；恒指基准 22958 而非 23294）→ 模型据此写的跳空与「收在区间下沿」线索全部错位 | `last_trading_date()` 重写：日 K 最大日期 == 今天时，只有本地时间 ≥16:10（收市竞价结束）才算「今天已完成」，否则取上一交易日；<16:10 的盘前/盘中行为不变。实测复采后 `hist` 末根＝10-30、`adr.hk_ref_close`＝97.05、`amount_yi_hkd`＝2143.18 |
| 2 | **港股没有成交额/成交量字段** → 模型写「成交 2143 億港元」无源可查，被溯源标可疑（值其实对，源里本来就有） | `collect_hk_stocks` 带出 `turnover_yi_hkd`（個股，億港元）与 `volume_share`（股）；`tencent_kline` 带出日 K 第 6 列 `amount_hkd/amount_yi_hkd`（整市成交额，实测 10-30＝214,317,819,786 港元＝2143.18 亿）；模块 6 表格新增成交额/成交量两列，并明确写「個股与整市口径不同，勿混用」。注意坑：**个股 `rt_hk` f[11] 单位是港元，指数 `rt_hkHSI` 的 f[11] 是千港元**，所以整市成交额一律取日 K 的 amount |
| 3 | **模块 11 只有四条方向性路径，缺「盘整震荡」** | `derived` 新增箱体/量能度量：`avg_range_5d_pts`（近5日平均振幅）、`last_range_pts`、`range_vs_avg5_pct`、`avg_turnover_5d_yi_hkd`/`turnover_ratio_vs_5d`（缩放量）、`open_votes`（开盘方向多/空票数与差值）、`implied_gap_vs_avg_range`、`oscillation_score` 0-4；证据骨架表加**第五行「區間震盪（箱體拉鋸／平開）」**，并列出成立条件（开盘票接近平衡、隐含跳空<近5日均振幅的0.5倍、振幅收缩、缩量）；prompt 要求五条路径概率之和≈100% 且必须写出箱体上下沿；`【預測】`新增 `osc_prob`，回填时判 `實際震盪`（\|收盤−開盤\|≤30 點）并算 **震盪 Brier / 判定正确率**；另外对模型给的全日区间宽度做相容性检查（与近5日平均振幅差 2.5 倍以上或 0.4 倍以下 → 写进 `validation.notes`） |
| 4 | **CCASS 差分文案误导**：`兩日快照（2026-10-29 → 2026-10-29）無可對齊的持股變動`——同一天内跑两次时两期快照的「數據日」相同（CCASS 披露滞后 T+1），不是故障 | `ccass_diff` 新增 `status="same_date"` 与准确说明（等下一个数据日才有差分）；表格与缺数提示沿用该文案 |
| 5 | **ADR 表头写死「盤後」**，而这一轮 ADR 的 `after_hours` 来自美股盘前（07:36AM EDT）| `collect_adr_premarket` 把 `window` 带进 `after_hours`；模块 1/3 表头与派生指标标签按 `window_mix` 自动改成「盤前/盤後」，并在表下加口径警示 |
| 6 | 南向连续天数写成「10 日流出」，其实是历史窗口上限（只回传 10 条） | 触及窗口上限时输出「≥10 日」，`flow.south_streak_capped=true` |
| 7 | `ma10` 恒为 None（日 K 只取 8 根）；`--from-data` 复跑旧快照时沿用了旧结构的 `derived`（没有 box） | 日 K 取 12 根；复跑时若 `derived` 缺 `box/ext_label` 则重算 |
| 8 | Discord 只发 md（HTML 里那 7 张图看不到） | 按要求同时附 `briefing.md` + `briefing.html`（`notify` 本就支持多附件与 `text/html` MIME）；日志打印「附件 N 個」；新增离线测试断言两个附件 + MIME + md 已剥离推理链 |

### v3.2.1：21:54 那次崩在 derived（美股盘中触发的新场景）

21:54 北京 = **09:54 ET，美股正在盘中**（你这次是 cron-job.org 在 21:54 触发）。这个时窗带来两个新问题：

| # | 问题（实测） | 修法 |
|---|---|---|
| 9 | **`AttributeError: 'NoneType' object has no attribute 'get'`（derived.py:72）→ 整次运行 exit 1**。美股盘中时新浪 `gb_` 的 f[21..24] 是空的，`collect_us_afterhours` 会写出 `after_hours: None`（**键存在但值是 None**），而 `.get("after_hours", {})` 对这种情况仍返回 None，下一层 `.get("pct")` 就炸。这与上次 `_validate_data` 崩的是同一类地雷 | ① `derived` 里所有取值改成逐层 `or {}`（新增 `_ext_pct()` 统一处理）；② **`collect_all` 给 `derived.compute` 包上 try/except**：派生层再也不敢杀掉整次运行，失败时写 `derived.error` 并在模块 11 注入「程序未给出派生证据」的降级说明；③ `markdown_table` 对 `{"error": …}` 降级输出；④ 新增回归测试：用 `after_hours=None` 的行跑 `derived.compute` |
| 10 | 美股盘中触发时，表里「常規盤收盤」「ADR 現價」其实是**盘中最新价**（`afterhours_count=0`、`window_mix={}`），模型却会被要求写「隔夜美股收盘」 | `timing` 新增 `us_phase`（`us_pre`/`us_regular`/`us_afterhours`/`us_closed`，用 `America/New_York` 判定、含 DST）+ `us_et_now` + `us_phase_note`；简报头部「時窗說明」与校验提示都会带上；prompt 明确要求按 `us_phase` 措辞（盘中不得写「收盘/收高」） |
| 11 | 「ADR 基准不一致 0700.HK: 日K=383.6 vs 新浪prev_close=377.6」刷 5 行 WARNING | 这是**误报**：收市后采集时 `last_trade_date=今天`，而新浪 `prev_close` 是昨天收盘。互证改为按基准日选比较对象（`as_of_date == 基准日` 时比 `last`），并降级为 INFO |

本地已按 22:29 北京（=10:29 ET，美股盘中）复采 + 复跑渲染：`us_afterhours=partial`、`afterhours_count=0`、`us_phase=us_regular`、五条路径骨架正常输出、`exit=0`（这个时窗以前必崩）。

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
10. **三系統技術判斷（v4.3；v4.1 取代旧版「關鍵支持/阻力位」）**：量價系統（獵人）、動量系統、纏論系統＋**三系統綜合**（v4.3 起 **雙均線系統** 與 **VCP 系統** 退出簡報任務，引擎與參數保留喺倉內可重開），各自按自己的規則给**做多/做空/觀望＋入場/止損/目標＋R:R＋回測勝率與累積點＋實盤勝率與累積點**，再加「五系統綜合」（≥3 票才下注）；**v4.2 加 10D 多週期層**：日線定趨勢與位置 → 30 分鐘搵切入點（日線觀望當日唔開單），加兩條輔助判斷當日方向（現貨開市**裂口**的先補/延續統計、牛熊證**重貨區優先攻擊方向**），出場按「30m 前高/前低減半 → 推保本 → 目標價或 16:00 收市了結」，並與「唔推倉（固定止損/目標）」**兩組並列**給勝率、累積點、保本出局占比、剔走保本後勝率與點數中位數
11. 开盘预测总结 + **五條路徑**（高開高走 / **高開低走（反轉）** / **低開高走（反轉）** / 低開低走 / **區間震盪（箱體拉鋸）**，各给概率、触发条件、开盘后 30 分钟确认信号、失效条件；箱体上下沿用「参考收盤 ± 近5日平均振幅的一半」与模块 10 五系統給出的位階交叉校验）→ 文末**预测回填命中率**附录（方向 / 跳空区间 / 全日区间 / **路径命中** / **实际反转比例 + 反转概率 Brier** / **实际震荡比例 + 震荡概率 Brier**）＋**散戶反指勝率**附录＋**五大系統回測/實盤**附录

HTML 图表（9 张）：牛熊街货双向条形（牛蓝 `#2563EB`／熊红 `#DC2626`）、**恒指一年 × 牛熊街货档位叠加图**、恒指/恒生科技走势、**ADR 折溢价正式盘 vs 盘后**、**七巨头常规 vs 盘后涨跌幅**、**南向逐日净买入**、**牛熊街货六日趋势（旧→新）**、**恒指逐日「开盘跳空」vs「收盘较开盘」**（用来直观看高開低走/低開高走历史上多久发生一次，图上标注近 N 日反转次数）、**五大系統累積贏輸點數曲線（v4.1）**。

## 三、部署到 GitHub（手动运行）

1. 把本目录推送到 GitHub 仓库。
2. Secret：`NVIDIA_API_KEY`（必填）、`DISCORD_WEBHOOK_URL`（可选）。
3. `Actions` → `Daily HK-US Stock Briefing` → `Run workflow`：
   - `briefing_date` 留空 = 今天；填日期 = 补跑（注意实时源只有当前行情，补跑请配合 `--from-data`）
   - `collect_only=yes` = 只采集落 `data.json`，不调模型（排障/零成本验证）
4. 成功后 `output/<日期>/`（md/html/data.json/health.json）与 `state/state.json` 提交回仓库；
   Discord 会收到**一条消息**：Embed 摘要（开盤總判斷/開盤預測總結/隔夜美股與盤後/宏觀與資產 + 程序解析的開盤路徑一行）+ **两个附件 `briefing.md` 与 `briefing.html`**（HTML 里 7 张 ECharts 直接可看，日志会打「附件 2 個」）。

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
python tests/run_all.py               # 离线测试（解析/渲染/表格/南向/差分/溯源/三系統/30m 多週期/引擎静默异常，333+ 项）
```

## 五、数据源（全部免 API Key）

| 模块 | 主源 | 互证 / 备份 | 说明 |
|---|---|---|---|
| 美股指数/板块/权重股 | 新浪 `gb_*` | 腾讯 `usINX/usDJI/usIXIC` | 收市后 `f[1]`＝常规盘收盘价；`f[26]` 前收盘；`f[25]` 美东时刻 |
| **美股盘后 AH** | 新浪 `gb_*` **`f[21..24]`** | `stockanalysis.com`（`ep/ec/ecp/es`）、`yfinance` `prepost` 分钟线 | OTC ADR（TCEHY/MPNGY）无盘后字段，实测确认；指数无盘后 → 用期指 |
| **美股期指/VIX 期货/A50** | 新浪 `hf_ES/hf_NQ/hf_YM/hf_VX/hf_CHA50CFD` | — | 近 24h 连续，盘后与亚洲时段的方向代理 |
| 港股/ADR/汇率 | 新浪 `rt_hk*` / `gb_*` / `fx_*` | 腾讯日 K | rt_hk 的 `f[17]/f[18]` 为数据时点（v2 起解析）；**v3.2 起带出 `f[11]` 成交额(港元)与 `f[12]` 成交量(股)** |
| **恒指整市成交额（量能）** | 腾讯日 K 第 6 列 `amount_hkd` | — | v3.2 新增。注意 `rt_hkHSI` 的 `f[11]` 单位是**千港元**（个股才是港元），所以整市成交额只认日 K 的 amount；缩量/放量与箱体宽度都靠它 |
| ADR 折算基准 | 腾讯 `fqkline` 日 K（`last_trade_date` 当日收盘） | 新浪 `prev_close` 互证（偏离 >0.5% 记日志） | 避免「新浪会话切换」导致的 T-2 锚定错误 |
| 恒指期货（夜期） | 新浪 `hf_HSI` | yfinance `HSI=F` | OI 无确认的免费字段（`hf_` 尾部字段含义未证实），简报标注暂缺 |
| 2Y/10Y 美债 | FRED `fredgraph.csv`（重试×3） | yfinance `^TNX/^FVX/^IRX` | 2Y 无对应 yfinance 符号时暂缺 |
| VIX / DXY / 亚太指数 | 东财 `push2 stock/get`（`100.N225/100.KS11/100.SPX/100.NDX/100.DJIA/100.HSI/124.HSTECH/100.UDI`，带 `f86` 时间戳） | yfinance（**自动剔除未收盘 partial bar**）、新浪 `int_nikkei` | 每个指数附 `session_state`：`已收盘` / `盤中未收盤` |
| A 股指数 | 新浪 `sh000001` 等 | — | 字段与 rt_hk 不同，走独立 `parse_a_share` |
| **南向资金** | 东财 datacenter `RPT_MUTUAL_DEAL_HISTORY` | `push2 kamt/get`（当日盘中）、`state.southbound_history` | 单位：百万元 → 亿元；001/003/005（北向）净买额已停止披露，为 null |
| 恒指/恒生科技/港股个股日 K | 腾讯 `fqkline` | yfinance | v2 起过滤 `date > last_trade_date` 的 partial bar |
| CCASS | 港交所 `searchsdw.aspx`（ASP.NET 表单） | — | v2：快照落 `state`，次日差分（`sortBy=shareholding`，非变动排序） |
| 牛熊街货 | 恒生 `cbbcBandChart` JSON | —（**未改用 UBS**，原因见下方「八·2」） | v2 额外取 `d1..d6` 做 6 日趋势与重货带。**v4.1 口径更正**：`d1..d6`/`sumBull`/`sumBear` 的單位是「**相對期指張數**」（按恒指期貨合約歸一），唔係牛熊證實際張數；舊版圖與正文寫「878 張」属口径错误，现已全部改标 |
| 五大系統用的长日 K | 腾讯 `fqkline`（`SYSTEMS_HIST_BARS=900`，实测 2023-03-23 → 今） | yfinance | v4.1 新增 `hsi_history.HSI_LONG/HSTECH_LONG`；**不进模型 prompt**（`prompt._slim` 剔除），只给 `briefing/systems.py` 做走前式重放 |
| 30 分鐘現貨恒指（v4.2） | yfinance `^HSI` interval=30m period=60d → Yahoo v8 直取 → 腾讯 `mkline` → **easy-tdx 通達信 `HK_INDEX/HSI`（可選，未裝就跳過）** | — | 实测 828 根 / 60 個交易日；TDX 单请求上限 700 根 ≈ 64 个交易日（**唔係更深历史**），但 63 日逐日与腾讯 fqkline 收市价 **完全一致** → 当第二独立路 + 互证用。**恒指期貨 30m 無免費源**（HSI=F、MHI=F 皆空），故裂口与前高前低一律用现货口径。本机连续请求会被 Yahoo 限流（429/403）→ 10D 写「本期不可用」，不用近似值补 |
| 牛熊檔位街貨的按日歷史（v4.2，輔助層） | 恒生 `cbbcBandChart?sdate=<日期>` 逐日回看（`CBBC_BAND_DAYS=60`） | — | 取回后缓存进 `state["cbbc_bands"]`（只留最近 60 天），之后每天只补新增那一天；用於「優先攻擊方向」嘅命中率统计，as_of 严格早于当日 → 无前视。**v4.8.7**：連隨兩個交易日取數失敗即停手（避免站點改版時 3 URL × 60 日 = 180 個請求） |

## 六、定时触发：用 cron-job.org 调 GitHub（当前方式）

GitHub 自带的 `schedule:` 没启用（你按之前决定不改），实际由 console.cron-job.org 定时调 GitHub API 触发。两种调法本项目都支持：

**A) `repository_dispatch`（推荐，参数放 JSON body，v3 已在 workflow 里接收）**

```bash
curl -X POST https://api.github.com/repos/OWNER/REPO/dispatches \
  -H "Authorization: Bearer <PAT>" -H "Content-Type: application/json" \
  -d '{"event_type":"run-briefing","client_payload":{"briefing_date":"","collect_only":"no"}}'
```
cron-job.org 的 URL Task：Method=POST、Headers 两条、Body 用上面 JSON。
PAT 用 Fine-grained，只给目标仓库 **Actions: Read and write permissions**（Workflow permissions）。

**B) `workflow_dispatch`**

```bash
curl -X POST https://api.github.com/repos/OWNER/REPO/actions/workflows/daily-briefing.yml/dispatches \
  -H "Authorization: Bearer <PAT>" -H "Content-Type: application/json" \
  -d '{"ref":"main","inputs":{"briefing_date":"","collect_only":"no"}}'
```

**几个坑（都会静默失败）**
- 被触发的 yml 必须存在于**默认分支**，否则 API 看着像成功但不会跑。
- `event_type` 必须等于 yml 里的 `types: [run-briefing]`，拼错 = 无任何运行。
- cron-job.org 的失败重试会**触发第二次**运行；yml 里 `concurrency.cancel-in-progress: false` 让它排队而不是把正在生成那次砍掉。
- cron-job.org 的任务时区建议设 `Asia/Shanghai`，固定 **工作日 08:30**（=00:30 UTC）。它按你选的时区跑，不受 GitHub「cron 一律按 UTC」的影响，也不需要你处理 GitHub 的 DST 问题。

**美股盘后与夏令时（这次改动后不需要你手动挪时间）**
- EDT（约 3 月中～11 月初）：盘后时段 = 北京 04:00–08:00 → 08:30 采集拿到的是**盘后最终值**。
- EST（约 11 月初～3 月中）：盘后时段 = 北京 05:00–09:00 → 08:30 采集时盘后还差 30 分钟，拿到的是**进行中快照**。
- 程序现在会自己分辨并写进 `timing.ah_status`（`settled` / `live` / `stale` / `pre_session`），简报头部与模块 1 的措辞会跟着变。想全年都拿最终值，就把冬令时的任务挪到 **09:05**（仍在港股 09:30 开盘前）。

**触发时刻漂了怎么办**：这次就是 15:36（恒指盘中）被触发的。程序不再假装「盘前」——标题会写「採集於恒指盤中」，正文顶部有 `時窗說明`，并且预测与回填自动指向**下一交易日**（`timing.target_date`），不会拿已发生的开盘去验证。

**只想体检数据源**：`Run workflow` → `collect_only=yes`（不调模型、不花钱），或直接看 `output/<日期>/health.json` 与日志里的 `[collect] total …`。

## 七、自定义

- 覆盖股票 / ADR 折算比 / AH 名单 / OTC 例外：`briefing/config.py`（`HK_CORE`、`ADR_MAP`、`US_MEGACAP`、`AH_SYMBOLS_SINA`、`AH_NO_AH_MAP`、`CCASS_WATCH`）
- 数据源开关：`USE_YF / USE_YF_AFTERHOURS / USE_STOCKANALYSIS_AH / USE_EM_INDEX / USE_YF_PRIMARY_ASIA`
- 提示词与模块结构：`briefing/prompt.py`；程序表格：`briefing/render.build_tables()`
- **五大系統（v4.1）**：开关 `SYSTEMS_ON=0` 可整体关掉；历史长度 `SYSTEMS_HIST_BARS`（默认 900）；
  **所有阈值集中在 `briefing/systems.py` 的 `P` 常数表**（61.8/70% 容忍带、延伸四檔、R:R、密集 2%、
  g250 时钟带、VCP 收窄 0.75（已退用）、动量时间止损 3 根、缠论 min_bi_len=6、综合 **≥2 票**（v4.3 起）…），
  改任何一个都必须在 `CITES`/README 里说清改了哪个，否则胜率就不可比；
  实盘单在 `state["sys_signals"]`（6 条/日，400 条裁剪），删掉即清零重来。
- **多週期層（v4.2）**：`HSI30_ON=0` 关掉 30m 层（只留日線層）；`HSI30_MINUTES`（默认 30）、`HSI30_RANGE`（默认 `60d`，Yahoo intraday 上限）、`CBBC_BAND_DAYS`（默认 20，档位快照回溯天数）；
  **30m 尺度参数集中在 `briefing/intraday.py` 的 `P30_DEFAULTS` + `p30_params()`**（8/21/55 根均線、VCP 8/40、动量 16 根、缠论 min_bi_len=4、挂单 4 根、日内 max_hold 8、減半位=已确认 30m 前高/前低、保本開關 `breakeven_after_half`、收市了結 `close_at_session_end`）；改任何一个都要同时改 README，否则「推倉 vs 唔推倉」的对照就失去可比性。
- **【預測】結構化行（v4.2 預設關閉）**：`PREDICTION_LINE=1` 可恢复模型输出该行 + 次日回填 + 「開盤預測回填」附录 + Discord 路径/准确度字段；默认 0 时 `predict.py` 相关函数与测试保留但停用。
- 图表配色：`briefing/config.py` 的 `CHART_STYLE`（保持牛蓝/熊红约定）
- Discord 图片附件（叠加图 PNG）：`CHART_PNG_ENABLED=0` 可关掉；`CHART_PNG_WIDTH/HEIGHT/SCALE` 改尺寸；
  字体族 `CHART_PNG_CJK_FAMILY`（Runner 上是 `Noto Sans CJK SC`，本机可设 `Microsoft YaHei`）；
  `CHART_PNG_NODE` 换 node 路径；`CHART_PNG_FONT_FILES="a.ttf;b.ttf"` 直接喂字体文件（Runner 装不到字体时用）

## 八、已知限制

- **CCASS**：免费表单不稳定，总超时 120s；差分需要**连续两期**快照（首次运行只有静态结构）。
- **CCASS 排序字段**：目前按持股比例排序取前 10，若参与者掉出前十则差分看不到（要覆盖全部变动需分页或换排序，待实测）。
- **CCASS 披露滞后 T+1**：同一天内跑两次会得到同一个「數據日」的快照，差分会显示 `same_date`（不是故障），要等下一个数据日才有增减持信号。
- **2Y 美债在 Runner 上不稳**：FRED `fredgraph.csv` 两次运行都读超时（已降到 20s×2）→ 缺 2Y 时改用 yfinance 的 10Y/5Y/13W 并注明；如需 2Y 可加官方 Treasury CSV 备用源（本机在内地网络打不开，无法验证，故暂未接）。
- **OTC ADR 无盘后**：腾讯(48.60)、美团 ADR 属粉单 OTC，无正式盘后时段；模块 3 对应行明确标注，不用「数据缺失」误导。
- **南向单位**：东财 datacenter 金额单位经自证为**百万元**（006=002+004 逐日成立），币种（人民币/港元）仍需按东财页面再核一次；`config.EM_MUTUAL_UNIT_TO_YI` 一处可调。
- **恒指 OI**：新浪 `hf_` 尾部字段（f[10]/f[11]/f[14]）含义未确认，不敢当持仓量用，标注暂缺。
- **新闻/财报事件**：仍未接入。已实测 `api.nasdaq.com/api/calendar/earnings?date=YYYY-MM-DD` 免 key 可用（含 EPS 预期、市值、时段），可作为下一步的事件面数据源。
- **补跑**：新浪/东财/腾讯均为实时接口，`BRIEFING_DATE` 补跑取到的是「当前」行情；真正的历史重跑请用 `--from-data output/<date>/data.json`。
- **`gb_` 的 f[21..24] 不总是盘后**：美股盘前时段（ET 04:00–09:30）这组字段会被**盘前**报价占用（实测 19:36 北京触发时 `window_mix={pre_market:23}`）。程序按时间戳判定并自动改表头/标签（模块 1、模块 3、派生指标），ADR 也跟着改口径。
- **交易日历只跳周末**：`timing.target_date` 不含港股/美股假期（靠行情源的数据日间接识别休市）。假期前后回填会出现「无该交易日 K 线 → 跳过」，不会算错，但少一条样本。
- **五大系統（v4.1）嘅边界（一定要睇呢条）**：① 全部**日線級**——本機攞唔到恒指分钟序列（腾讯 mkline 域名解析不通），所以 Warrior 动量/日内口径只能用日线近似，`time_stop=3 根日 K` 唔係「日内」；② 缠论**只到笔＋笔中枢**，线段层未实作（原著特征序列本身多义，同一张图线段数可差 5 倍），所以缠论一列对参数最敏感；③ 指数**无成交量**，凡量能条件一律用成交额（亿港元）代理；④ 统计**未计手续费/滑点/期指换仓/牛熊证财务费用与被收回风险**，「累积点数」係恒指点数、唔係账户盈亏；⑤ 胜率为**同一段样本内**的镜像重放，未做样本外隔离、未做参数寻优（反过嚟讲：换参数就换一套胜率，呢点已喺附录红线写明）；⑤ 復跑旧快照（`--from-data`）时若 `target_date ≤ 最后已收盘日K`，实盘单会**主动拒绝记录**（防同一根 bar 先判断后成交嘅前视污染）。
- **整体断网**：`core_data_ok()` 会拦下空简报（`exit 3` + Discord 告警），不会发布一份全暫缺的简报；快照仍会落盘便于排查。
- **图片附件（v4.0）**：靠 runner 上 `npm install`（echarts+resvg-js）与 `fonts-noto-cjk`，两步都是 `continue-on-error`。任一失败只会少图片、不缺文字，原因写在 `output/<日期>/chart_overlay.log`（exit 2＝数据不足、exit 3＝缺依赖该跑 npm install、exit 4＝渲染异常）。本机没装 node 依赖时想只看网页：`CHART_PNG_ENABLED=0`。
- **多週期層（v4.2）嘅边界**：① 30m 只能回溯 **60 個交易日**（Yahoo 現貨 intraday 上限），所以 30m 胜率/点數只是短期记录，10A 的日線層（900 根）先係长期统计，两者口径不可混用；② **恒指期貨 30m 无免费源**（HSI=F / MHI=F 实测皆空），裂口与前高前低一律用**现货指数**口径（恒指无夜盘、12:00–13:00 午休另有一次跳空），不得与夜期升贴水混算成「缺口」；③ Yahoo 对 intraday 有速率限制，本机连续请求会 429/403 → 10D 直接写「本期不可用」（不用日线冒充 30m），GitHub Runner 上通常正常；④ 推倉会把大量「只赚几个点嘅保本出局单」计成赢 → **一定要睇「保本出局」占比、「剔走保本後嘅勝率」同「點數中位數」**，唔好只睇勝率嗰一欄；⑤ 30m 層**暂无实盘纸面单回填**（日内台账未做），实盘记录仍只有日線層 6 條。
- **仓库体积（v4.8.6 更正并处理；旧版「≈550KB」已严重过时）**：线上实测（run 45757805548，日內層已關）每期 `output/<date>/` 合計 **976 KB**，其中 `data.json` **716 KB**、`briefing.html` 93 KB、`chart_overlay.png` 75 KB、`chart_overlay.json` 19 KB、`briefing.md` 60 KB。`data.json` 入面嘅大頭係 `hsi_history` 336 KB（`HSI_LONG`＋`HSTECH_LONG` 各 900 根 ≈ 230 KB）、`hsi_30m` 133 KB（767 根 bars）、`cbbc_bands_hist.by_date` 20 KB。開住日內層時 `hsi_5m.bars`（4,200 根）再加 729 KB → 單期 1.84 MB。**全部 commit 入 git 就係一年 ≈ 350 MB，而且 git 歷史永遠刪唔返。**
  v4.8.6 做法（唔使手工刪嘢）：
  1. `data.json` 改做**精簡版**（剔 `*_LONG`、`hsi_30m/hsi_5m.bars`、`cbbc_bands_hist.by_date`，並喺入面寫明完整版喺邊）→ 716 KB 變 **181 KB**；每日 commit 由 **976 KB 降到 366 KB（−62%）**，一年（250 期）**220 MB → 89 MB**。
  2. **完整版**落 `output/<date>/data_full.json.gz`（gzip 後 **118 KB**，比精簡版仲細），`.gitignore` 排走 → **artifact 有、git 冇**。`--from-data output/<date>/data.json` 會自動改用旁邊嘅 `data_full.json.gz`，所以**回測／復現能力冇損失**（舊 README 講「唔好手工刪 HSI_LONG」嘅顧慮，由兩檔制解決）。
  3. `chart_overlay.png` 都排走 git（75 KB／日 → 19 MB／年）；`chart_overlay.json`（圖嘅可復現規格，19 KB）**保留**，本地可以重畫。
  4. `SYSTEMS_ON=0` 且 `INTRA_ON=0` 時**唔再請求 900 根長序列**（慳 230 KB／日 ＋ 一次騰訊 fqkline 請求）。
  5. 回測報告改落 `docs/hkex_iv_backtest_<freq>.md`（**固定檔名、覆蓋**），唔再喺倉庫根目錄堆帶日期嘅 40 KB md。
  仍然想再細：`HSI30_ON=0`（再省 133 KB／期，但會斷 `cbbc_bands_hist` 累積與疊加圖檔位線）、`CBBC_BAND_DAYS=20`、或把 workflow 保留日數由 20 降到 10。
- **思考链**：单次运行（含采集）通常 1~4 分钟；Actions 超时上限 30 分钟。

## 八·2、牛熊證數據源：現源、時效、同點解唔換 UBS（用戶 2026-11-20 问）

- **现源（v4.8.7 更正；舊 URL 已失效）**：`https://www.hangseng.com/warrants/zh-hk/data/cbbcBandChart?pricedetails=0&ucode=HSI&step=10&spread=100&sdate=<日期>`（恒生銀行「認股證及牛熊證超級市場」，資訊由財經智珠網／港交所資訊服務提供）。**全市場口徑**（所有發行商合併），正係模块 9 同「散戶反指」第一票要嘅嘢。
  - **2026-11-30 站點遷移記錄**：舊站 `cbbc.hangseng.com/*` **全部 301 → `https://www.hangseng.com/warrants/`**，跟住 301 會攞返一個 153 KB HTML 站殼，所以舊 URL 嘅現象係「HTTP 200 但唔係 JSON」，`r.json()` 報 `Expecting value: line 1 column 1`。代碼現在會**逐一試候選 URL**（`sources._CBBC_BASES`：新站 zh-hk → 新站 en → 舊站），失敗原因記落 `data.json` 嘅 `cbbc_street.attempts`。
  - **⚠️ 判據地雷**：新站返 JSON 時 **`Content-Type` 照樣寫 `text/html`** → 判斷係唔係 JSON 一定要睇 **body 開頭係唔係 `{`**，唔准睇 content-type。
  - **點解係呢個 path / 下次改版自救**：新站圖嘅 JS `https://www.hangseng.com/warrants/home/js/page/cbbc/osMap.js` 入面有 `$.getJSON(\`${window.basePath}/${lang}/data/cbbcBandChart?...\`)`，`window.basePath = '/warrants'`、`lang = 'zh-hk'`。即係：**源再斷就喺新站 chart page 搵 `page/cbbc/*.js`，喺入面搵 `data/cbbcBandChart`**，唔使估。
  - **自家兜底（真正獨立嘅免費源探唔到，見下面「備用源實測」）**：成功時完整街貨會存落 `state["cbbc_last"]`；全組源失效時退回上一個成功日嘅值並標 `status=stale`（`CBBC_STALE_MAX_DAYS=3` 日內先准退，過期照樣 missing）。stale 時模組 9／兩張圖／反指票都要寫明數據日。
- **時效（實測 2026-11-20 03:00）**：要求 `sdate=2026-11-20` → 返回 `sdate=2026-11-19`，`udates=[11-19,11-18,11-17,11-16,11-13,11-12]`。即係**收市後更新嘅 T-1 結算值，唔係即時**。對 08:30 盘前触发而言，呢個已經係全世界都攞唔到更早嘅值（港交所自己嘅每日街貨報告同樣 T+1）。代码里 `street_stale` 会标「连续两期 as_of 相同＝未更新」。
- **单位地雷（v4.1 已改标）**：`d1..d6`、`sumBull/sumBear` 都係「**相對期指張數**」（按恒指期貨合約歸一），唔係牛熊證實際張數。旧版图上/正文写「878 張」会误导，现在图上、正文提示、prompt 写法三处都强制写「相對期指張數」。
- **为什么不换 UBS**：① **口径变窄**——UBS 係其中一個發行商，佢公布嘅街貨只覆盖 UBS 自己发行嘅产品，换过去模块 9 同反指第一票就从「全市场拥挤度」变成「单一行嘅货底」，六日趋势与占比全部要重新解释；② **技术不稳**——本机实测三个入口全部不通：`wss.ubs.com` DNS 解析失败、`research.ubs.com` 连接失败、`www.ubs.com/hk/tc/derivative_warrants/cbbc.html` 回 **403（Akamai 挡）**，喺 Runner 上靠 scrape 网页会日日断；③ **时效没有改善**——UBS 街货统计同样收市后更新，不会比 T-1 更新。
- **如果将来要加**，有意义嘅係**加多一层发行商维度**（UBS/法興自己嘅上市與收回數據，當「邊個發行商嘅證被殺得多」嘅旁證），或者用港交所官方每日報告做互证（本仓已实测 HKEX 每日 xls 404，本机连 hkex.com.hk 都 DNS 不通）——而唔係替换走恒生。
- **備用源實測（2026-11-30，用戶問「可唔可以設其他備用源」）**：真正獨立（唔靠恒生）嘅免費「街貨按收回價分帶」源，我逐個探過，**全部不可用**：
  | 候選 | 實測結果 |
  |---|---|
  | AASTOCKS 牛熊版塊（`/tc/stocks/cbbc/*` 任何 path） | 200 但係同一個 34 KB 攔截／跳板頁，冇街貨內容 |
  | etnet 牛熊（`/www/tc/cbbc/index.php`） | 404 |
  | 中銀國際（`bocionline.com/.../cbbc/`） | 404 |
  | DBS 結構性產品 | 502 |
  | HKEX「結構性產品統計 / 產品搜尋」page | 404（我猜嘅 path；HKEX 官網本身亦冇「按收回價分帶街貨」呢個口徑） |
  | SG（`sgcfn.com.hk`） | TLS 連線失敗 |
  結論：**呢個口徑只有恒生／發行商一條路**，所以 v4.8.7 嘅第二層防線係「多候選 URL ＋ 自家 stale 兜底 ＋ 失敗原因落檔」，而唔係随便换个源冒充。另有自建備用方案：新站 JSON 每檔帶 `recom[]`（實際未到期張數 `os`、發行商、溢價、對沖比），可以做第二口徑互證（未做）。

## 八·3、第三方推薦嘅 TDX 源（easy-tdx / stock-sdk）：逐條實測核對（用戶 2026-11-20 問）

外部推薦話「`pip install easy-tdx`、MIT、免 key、原生支持缠论多级别联立、覆盖港股/美股，仲有 `stock-sdk` 支持港股 1/5/15/30/60 分鐘」。逐条实测（2026-11-20，本机 + PyPI/GitHub API）：

| 推薦講法 | 實測結論 | 证据 |
|---|---|---|
| `pip install easy-tdx` 开箱即用 | **唔得。PyPI 無呢個包**（`easy-tdx`、`easy_tdx`、`easytdx` 全部 404） | PyPI JSON API 三连 404；仓库 README 自己个 PyPI badge 都指向 404 页面 |
| 开源 MIT | ✅ 属实（LICENSE 文件係 "MIT License (c) 2025-present easy-tdx contributors"），但 GitHub API 嘅 license 字段显示 `NOASSERTION`（未被自动识别） | 落仓后读 LICENSE |
| 无需注册/API Key | ✅ 属实（直连通达信 TCP 端口 7709 / 7727） | 实测连接取数成功 |
| 覆盖港股 K 线 | ⚠️ **部分属实，但要用啱市场**：`HK_MAIN_BOARD`（2,563 只主板股票）**冇指数**；指数喺 `HK_INDEX`（323 项，含 `HSI` 恒生指数、`HZ5017` 恒生科技指数）。用啱 market 就攞到恒指日/周/月/1/5/15/30/60 分鐘 | 逐市场枚举 + `goods_list` 扫描；`HK_MAIN_BOARD` 用 code=`HSI` 返回 0 根 |
| 支持美股 | ✅ 属实（`US_STOCK` 13,608 项；另有 GE_STOCK/SG_STOCK/外汇/期货期权/宏观指标 `MACRO_INDICATOR`） | 同上 |
| 30 分钟历史更深 | **唔得**。单次上限 700 根、无 offset 参数 → ≈64 个交易日，同 Yahoo 60d（767 根）**同一数量级** | `count=4000` 仍只返 700 根（2026-08-20 → 11-20） |
| 数据对不对 | ✅ **对**：恒指 30m 聚合出嘅 OHLC 与腾讯 `fqkline` 日 K 互证 **63 个交易日收市价全部差 0.0 点**（例 11-19 O 23,049.65/H 23,049.65/L 22,772.21/C 22,841.62 两边一致）；00700 日 K 12 根亦与腾讯逐价一致。仅 2 日 high/low 有差（一日係窗口首日截断、一日 low 差 11 点≈0.05%）→ 已用「跨源互证」门槛（>0.3% 标「口径可疑」）显式暴露，唔让佢静悄悄错 | `tests/fixtures/hsi_30m_tdx.csv`（700 根真实样本）+ `tests/test_sources.py` 里 6 项断言 |
| 原生支持缠论、多级别联立 | **唔属实**。呢个仓（clong365/easy_tdx，102 stars）**完全无缠论代码**（grep 无 `缠论/chanlun/fractal/pivot/多级别`），CLI 只有行情类命令、无分析/回测。网上见到「内置缠论」的是另一个同名 fork（`V0idk/easy_tdx_1`，18 stars），唔係呢个 | 源码 grep + `cli/` 目录清单 |
| 备选 `stock-sdk` 支持港股分钟 K | **唔建议用**：PyPI 有（v0.4.1）但 summary 係「A股行情数据SDK」，`homepage` 係占位地址 `github.com/your-repo/stock_sdk`（无真实源码可审）、license 字段 None、依赖 `eltdx`（亦只覆盖 7709 沪深行情）、且 **`requires-python>=3.12`** → 本项目 Runner 用 3.11，装了会直接破坏环境 | PyPI metadata 逐字段 |

**落地做法（已写进代码）**：把 easy-tdx 接成 30m 的**第四顺位备源 + 互证**（`sources.tdx_hsi_30m()` / `norm_tdx_rows()`），`try/except ImportError` 保护 → 未装就跳过、唔进 `requirements.txt` 硬依赖；并处理咗两个会静致错嘅口径坑：① 通达信 30m 嘅 `datetime` 係 **bar 结束时间**（10:00 那根＝09:30–10:00），Yahoo 係 **开始时间** → 统一减 30 分钟，并有断言钉住；② TDX 对指数嘅 `amount` 量级同腾讯唔同（356,666 ≈ 腾讯 3,566.7 亿 → 单位係「百萬港元」），所以**只取 OHLC**，量能仍沿用原口径。⚠️ 服务器全是境内机房 IP（华为云/阿里云/腾讯云/中国电信），**GitHub Runner 上能否连通尚未验证**——若连唔到，该路会自动跳过，10D 继续用 Yahoo，不影响发稿。

## 八·4、本地回測取數與三級聯立回測（v4.2，用戶提供 Wind 本地集後新增）

用戶俾咗兩份本地資料（倉外：`D:\AI working place\Doubao\`），正正補上免費源俾唔到嘅深度：

- `日線數據_20261120\恆生指數_日K線_1986-2026.xlsx` → 恒指現貨日線 **10,099 根（1986-01-02 → 2026-11-19，40 年）**；同檔還有 `黃金_日K線_2006-2026.xlsx`（獵人系統 XAU 回測適用）。
- `恒指分钟数据_20241120-20261119\恒生指数_分钟K线_*.xlsx` → `HSI.HI` **現貨**（非期貨）分鐘 K 線，**492 個交易日**，sheet 含 1/5/10/15/30/60/120/240 分鐘（1m 162,421 根、5m 32,310、30m 5,376）。

**先互證再用（已跑，全部通過）**：Wind 日線 vs 通達信日線 → 重疊 **699 日、OHLC 零差異**；Wind 30m 聚合出嘅日 OHLC vs 騰訊日線 → 重疊 **39 日、零差異**。呢兩步係 `scripts/load_wind_hsi.py --verify` 自動做嘅，任何新源都要過先准落回測。
**口径紅線（做錯會靜悄悄污染統計）**：Wind 同通達信嘅分鐘時間戳＝**bar 結束時間**（09:35 表 09:30–09:35），Yahoo＝開始時間 → 載入時統一減返周期分鐘數（1m 嗰根標 09:30 嘅開市競價要挾返 09:30，唔准退成 09:29）；Wind 成交金額單位＝**港幣**（換成億港元先同日線一致）；Wind 係現貨、新浪嗰條係**期貨主連（2,534 根，2016-11 起，未做換月調整）**，兩者唔可以混做同一個策略嘅基准。

新增兩個工具（`scripts/`，快取寫 `backtest_data/`；呢個目錄**冇**加入 `.gitignore`——`hkex_iv_weekly.json` 係有意入庫嘅種子，commit 時注意唔好挐埋大檔案）：

| 工具 | 做咗乜 |
|---|---|
| `load_wind_hsi.py --verify` | 載入本地 Wind 集 → 標準 bar + provenance → 跨源互證（寫 `backtest_data/*.json`） |
| `fetch_backtest_data.py` | 免費源增量取數（騰訊日線 n≤2000 → 2018-10 起；新浪期貨日線；TDX 月線 1989/1990 起 / 周線 2013 起 / 60-30-15-5-1m 各 700 根；Yahoo 日線 max、30m 60d）＋按 key 去重增量 append ＋ 自動生成 `_check.json` 跨源對比 |
| `backtest_multilevel.py` | **三級聯立回測**：日線定大方向 → 30m 出結構位（entry/stop/目標/30m 前高前低）→ 5m 執行細節並收緊止損；自帶「推倉 vs 唔推倉」兩组對照與 `--no-5m-stop` 止損口徑對照 |

**三級聯立实测结果（2024-11-20 → 2026-11-19，492 個交易日；主規格＝閘門 same：同一系統嘅日線信號＋30m 信號都要同向；日線給得出方向 271 日；獵人共鳴門檻=3）**：

| 止損口徑 | 出场 | 筆數 | 勝率 | 累積點 | 期望/筆 | 平均 R | 保本出局 | 止損中位 |
|---|---|---|---|---|---|---|---|---|
| 5m 收緊（有地板） | 唔推倉 | 116（獵人） | 59.5% | +6,070 | +52 | 1.41R | 0 | 69 點 |
| 5m 收緊（有地板） | **推倉** | 116 | **66.4%** | **+7,668** | +66 | **1.98R** | 23（20%） | 69 |
| 只用 30m 止損 | 唔推倉 | 116 | 63.8% | +4,583 | +40 | 0.57R | 0 | 75 |

其他系統（推倉／唔推倉）：動量 24 筆 +289／−503；VCP 7 筆 −481／−781；纏論 8 筆 −219／−48；雙均線 1 筆。全部系統 156 筆／模式：推倉 62.8% +7,362 vs 唔推倉 53.2% +4,785（同一批信號兩種出场重放，唔係 312 筆）。

**换算 2 張大恒指（50 港元/點）**：獵人 116 筆 → 唔推倉 +607,000 港元、推倉 +766,800 港元；單筆中位止損 69 點 → 每筆風險 2 張 = 6,880 港元。**成本敏感性**（每張每回合總費用 ÷ 50 = C 點，屬假設、待業務填入你嘅实际佣金）：C=2（≈100 港元）→ 推倉累積 +7,436 點、期望 +64.1/筆；C=8 → +6,740、+58.1。保本出局嘅單平均只賺 35 點，所以費用唔係呢度嘅主要變數；**未建模嘅跳空止損與滑點先係**（止損按理想價成交）。用牛熊證则另計：權證比率、財務費用、強制收回 → 回測點數 ≠ 證嘅實際盈虧。

**四個「靜默 bug」教訓（全部已修並加回归測試；呢類 bug 會偽裝成市場結論）**：
1. `Ctx` 預計算均線窗口漏 `vcp.ma_slow` → 30m 覆蓋成 8/40 時 `sma[40]` KeyError，被 `safe_plan` 吞掉 → **VCP 日內零單**，睇落似「市場冇 VCP 形態」，實際 30m 信號率 9.4%。
2. `dual_alignment` 硬編碼 20/60/120 條鏈 → groups 一改即 KeyError（雙均線 30m 曾有 14.5% bar 靜默異常）；已按 groups 排序一般化（對預設組合完全等價）。
3. `clock_band` 斜率 ×250 寫死（250 根＝日線一年）→ 30m/5m 上年化失準、五個時鐘帶閾值全部錯；現按週期填 `ann_bars`（30m 5,412、5m 32,472）。
4. **減倉位（30m 前高/前低）無地板**：實測 p10 離入場只有 3–4 點 → 一入場就減倉、剩低一半變保本出局，造出大量只賺十幾點嘅假贏單。加地板 `max(0.6×ATR30, 15 點)` 之後 scratch 由 58（50%）降至 23（20%），**結論反轉：推倉同時提高勝率（+6.9pp）與累積點（+1,598 點、R 1.41→1.98）**。（先前版本報過「推倉提高勝率但減少累積點」，即係呢個 bug 造成，作廢。）

另外兩條方法學結論：
1. **5m 細節嘅價值係收窄止損、提高 R**（R 0.57→1.41），唔係提高勝率。第一版仲試過只用 5m 最近擺動點收止損 → 收到 3–14 點＝噪音級，勝率俾噪音打散、R:R 變異形（風險 3 點、目標幾千點），成組數字無意義；止損地板 = `max(0.6×ATR30, 0.5×ATR5, 15 點)`，且唔准寬過 30m 原止損。
2. **樣本深度與置信度**：116 筆嘅勝率 95%CI 約 50.4–68.0%（唔推倉）／56.8–74.9%（推倉），區間重疊 → 推倉帶嚟嘅勝率差幅未算統計顯著；但「同批單累積點差 +1,598」係確定差額。24 筆以下嘅系統（VCP／纏論／雙均線／動量）唔足以得結論。`--gate bias`（只用日線淨表決定大方向）係睇過主規格結果後先補嘅對照規格，按量化紀律屬「已見數據、事後規格」→ 只能當穩健性對照，唔准取代主結論。

## 八·5、恒指**期貨**回測與用戶規則（v4.4，2026-11-23）

用戶提供本地期貨數據集（`D:\Trading Course\data\`），並指定改用期貨做回測主體（用戶朝朝做期貨）。新增 `scripts/backtest_futures.py`。

**數據可用性（實測，決定邊個回測做得）**：

| 數據 | 結論 |
|---|---|
| `恒指期貨_日K線_2016-2026.xlsx`（主連日K 2,531 根，有成交量手／持倉量手） | ✅ 日線級回測主體。新浪條序列**已做換月調整**（月尾→月頭 \|gap\| 中位 0.071% vs 月內 0.064%）→ 裂口統計可直接用 |
| `cfd hsi future/`（HistData + Dukascopy + stitched，1m/5m/30m，2010→2026） | ⚠️ **分鐘級唔可用嚟出信號**：兩源 noise/signal = 0.91–0.98（30m 方向翻轉率 27–37%），只有日線 0.25 可用；CFD 日內高低幅度低估真實期貨約 22%（×1.27 校正）；volume 完全不可用（HistData 全 0、Dukascopy 係 tick 計數） |

**引擎新增兩條用戶規則**（`briefing/systems.py`，預設 `None` → 現有簡報行為零變化，開關才生效）：
- `hunter.target_ext` / `chan.target_ext`：結構目標唔夠 `min_rr×風險` 時改用 `target_ext×風險` 延伸位，而唔係直接放棄（引用 `X.target_ext`）。
- `momentum.max_waves`：只做前 N 個升浪／跌浪嘅回調，超過就明確拒絕（引用 `O.waves`）。`wave_count()` 定義 = 按時間順序嘅 pivot 序列，要「同向 pivot 遞進 **AND** 中間反向 pivot 都遞進」先算同一浪序列嘅延續（舊定義喺日線密 pivot 下永遠得 0/1，等於冇運作，已修並加回归測試）。

**期貨日線回測結果（走前式 2017-12-08 → 2026-11-19，2,271 個交易日；未計手續費滑點）**：

| 系統／配置 | 筆 | 勝率（95%CI） | 期望/筆 | PF | 最大回撤 |
|---|---|---|---|---|---|
| 獵人 **A＝2B 直接入**（score_min=0） | 76 | 50.0%（39.0–61.0） | **+59** | 1.38 | −3,548 |
| 獵人 A ＋ U1（R:R≥2／2.5R） | 78 | 50.0% | **+71** | 1.47 | −3,367 |
| 獵人 **B＝2B 後回調＋共鳴≥3** | 409 | 41.1%（36.4–45.9） | +14 | 1.08 | −8,804 |
| 動量 基準 | 258 | 41.9% | +13 | 1.06 | −5,508 |
| 動量 ＋ **只做前 2 浪**（用戶規則） | 225 | 44.4%（38.1–51.0） | **+35** | **1.18** | **−3,307** |
| 纏論（止損中位 2,177 點 → 每張 10.9 萬港元風險，唔適合朝朝） | 22 | 59.1%（38.7–76.7） | +239 | 1.67 | −1,995 |
| **三系統綜合（≥2 票，獵人 A）＋ U2** | **85** | **58.8%**（48.2–68.7） | **+315** | **2.62** | −2,850 |

三個要講齊嘅發現：
1. **用戶嘅浪數規則得到數據支持**：剔走 33 筆第三浪之後嘅動量單 → 累積 +3,265→+7,884、回撤 −5,508→−3,307。
2. **用戶嘅 R:R 規則喺日線層係「收緊目標檔位」而唔係「加延伸位」**：獵人原規則下 91% 信號 R:R<2（中位 1.62）；要求 ≥2R 之後佢自動揀延伸梯 2.618 檔 → 中位 R:R 變 2.62，`target_ext` fallback 幾乎唔使啟用（纏論 2,531 日得 1 次）。
3. **夜期橫盤區係「突破/延續」性質，唔係「反彈買入」**（用 Dukascopy 30m 計位置、真實期貨計盈虧，789 個橫盤夜期樣本）：支持跌破→聽日繼續跌 58.2%/+78 點；阻力被拒→繼續跌 55.8%/−64 點；阻力突破→繼續升 54.3%/+38；而**支持被拒（買入支持嘅直覺情況）恰恰冇邊際**（49.3%/−1 點）。直接喺邊界掛限價單：支持做多 +41 點/筆 PF 1.62，阻力做空 −69 點/筆 PF 0.44（方向嚴重不對稱）；0.5×寬度止損太窄，44% 入場當日即止損。
4. **裂口冇可用邊際**：現貨裂口跟住做 51.8%/+2.8 點、反向做 48.0%/−2.8 點；期貨裂口 51.2%/−1.7 點 → 統計上係擲硬幣，只能當描述唔能當訊號。

⚠️ 測試方法學教訓（已修）：夜期測試第一版用「當日收市」分類被拒/突破、再計「當日開→收」→ 得出 97% 命中，呢個係**循環論證**造成嘅假象。正確做法係計**聽日**表現，或假設喺邊界掛限價單後用日內 OHLC 模擬成交與同 bar 止損優先。

完整數字與數據邊界：`五大系統最終結果_40年.md`、`恒指期貨回測_20261123.md`（workspace）。

## 八·6、恒指期貨 **30m／5m** 日內回測（v4.5，2026-11-24）

用戶指出上一輪只做咗日線，要求補 30m／5m（數據量大就限最近 3 年）。新增 `scripts/backtest_futures_intraday.py`。

樣本：**2023-11-21 → 2026-11-20，738 個交易日**；30m 9,532 根、5m 52,791 根（Dukascopy，只留 **core 時段** 09:15–12:00 / 13:00–16:15）。日線方向用真實期貨日線（point-in-time）。執行規格：5m 切入 → 30m 結構位做止損 → 目標用 30m 結構位、唔夠 2R 就 2.5R 延伸 → **只掛當日單**、未觸發取消、翌日重掛 → 觸發後當日達標即推倉平倉、未達可跨日持有 → 同 bar 止損優先 → CFD 振幅 ×1.27 校正。

| 系統（60 日可見窗口＝貼近生產） | 筆 | 勝率（95%CI） | 期望/筆 | PF | 最大回撤 | 保本出局 | 止損中位 |
|---|---|---|---|---|---|---|---|
| **獵人 A＝2B 直接入** | 121 | 55.4%（46.5–63.9） | **+27** | 1.60 | −1,077 | 36% | 78 點 |
| 獵人 B＝回調＋共鳴≥3 | 105 | 48.6%（39.2–58.0） | +14 | 1.25 | −958 | 30% | 91 |
| **動量（只做前 2 浪）** | 25 | 48.0%（32.0–65.2） | **+62** | **2.11** | **−448** | 24% | 116 |
| 纏論 | 2 | 0.0% | −78 | — | −156 | — | 85 |
| 三系統綜合（≥2 票） | 4 | 60.0% | +200 | 6.76 | −87 | 20% | 170 |

四個要講齊嘅發現：
1. **日內層「2.5R 延伸」唔係 fallback，係主路徑**：掛單 257 單用 2.5R 延伸 vs 只有 10 單用 30m 結構目標。30m 結構位離入場太近，幾乎永遠唔夠 2R → 唔容許延伸就等於日內無系統。（日線層相反：延伸梯自動跳檔，fallback 幾乎唔使啟用。）
2. **獵人 A 好過 B，日線同日內一致**；但呢個結論**依賴數據源**——之前用現貨 Wind 日內得出「B 好過 A」，換到期貨 CFD 之後反轉。
3. **名義勝率有水分**：獵人 A 55.4% 之中 36% 係「減半倉＋推保本」嘅保本出局單；剔保本後勝率只有 30.8%。同其他口徑比較必須用「剔保本勝率」。
4. **窗口效應可量化**：60 日可見 vs 250 日可見 → 獵人 A 每筆期望 +27→+34（跌 20%）、回撤 −1,077→−700（升 50%），因為 60 日內搵唔到足夠遠嘅結構位；**但動量系統反而 60 日較好**（佢只食 20 根區間）。所以只能用 Yahoo 60 日分鐘線時，日內層應以動量為主、獵人為輔。

⚠️ 數據限制（必須同結果一齊報）：CFD 分鐘線 noise/signal 0.91–0.98（30m 方向翻轉率 27–37%）→ 日內結論屬初步；CFD volume 不可用 → 跑兩款（量能門 off／波動擴張代理），獵人 A 唔受影響（2B 唔靠放量），動量由 25 筆跌到 16 筆（放量係佢先決門）。全歷史可見窗口（window=0）因 O(n²) 未跑完，已中止。

完整數字：`恒指期貨日內回測_30m_5m_20261124.md`（workspace）。

## 八·7、獵人浪數上限 ＋ 反著做（v4.6，2026-11-24）

用戶兩條新要求：獵人（量價系統）都試「只做前兩個浪嘅回調」；以及既然勝率唔高，測**反著做**。
引擎新增 `hunter.max_waves`（預設 `None`＝行為零變化），CITES 登記 `H.waves`；`backtest_futures_intraday.py` 新增 `--hwaves` 與 `--flip none|fresh|mirror`。

**反著做兩種定義**：`fresh`＝方向取反、入場價同一個價位、止損/目標按新方向重推（盈虧比仍 ≥2，實際可執行）；`mirror`＝同一張單鏡像（止損↔目標對調 → 盈虧比變成 1/原值）。

**① 獵人加浪數上限：日線有用、日內冇用**

| 層級／款 | 唔限浪數 | 只做前 2 浪 |
|---|---|---|
| 日線 獵人 A | 78 筆 50.0% +71/筆 PF 1.47 | 65 筆 47.7% **+94/筆 PF 1.58** ✅ |
| 日線 獵人 B | 394 筆 38.8% +13/筆 PF 1.08 | 348 筆 38.8% +16/筆 PF 1.09 ➖ |
| 日內 獵人 A | 121 筆 55.4% +27/筆 PF 1.60 | 113 筆 54.9% +26/筆 PF 1.56 ❌ |
| 日內 獵人 B | 105 筆 48.6% +14/筆 PF 1.25 | 96 筆 47.9% +12/筆 PF 1.22 ❌ |

對照：同一條門套喺**動量**兩個層級都有用（日線 +13→+35/筆、回撤減 40%；日內 +52→+62/筆）。原因：動量做突破＝浪嘅延續，浪數有辨識力；獵人做回調／2B 反轉，浪數冇辨識力。**結論：浪數規則只應套喺動量（同日線獵人 A），唔應套喺日內獵人。**

**② 反著做：獵人 B 喺日內層係穩定反指**（738 日、60 日窗口、波動代理）

| 配置 | 全期 | 三段分項 |
|---|---|---|
| 獵人 B 順住做 | 96 筆 47.9% +12/筆 PF 1.22 | +17 / +15 / +0 |
| **獵人 B 反住做 fresh** | **95 筆 54.7%（CI 44.7–64.4）+64/筆 PF 2.54** | **+44 / +58 / +103** ✅ 三段全正 |
| 獵人 B 反住做 mirror | 107 筆 53.3% +43/筆 PF 2.00 | +19 / +51 / +71 ✅ |
| 獵人 A 順住做 | 113 筆 54.9% +26/筆 PF 1.56 | +14 / +71 / **−17** |
| 獵人 A 反住做 fresh | 115 筆 45.2% +5/筆 PF 1.10 | +14 / **−26** / +32 |
| 動量 順住做（前2浪） | 25 筆 48.0% +62/筆 PF 2.11 | +64 / +58 ✅ |
| 動量 反住做 fresh | 25 筆 52.0% **−3/筆** PF 0.94 | −4 / −3 ❌ |

**③ 日線層鏡像反做＝高勝率、負回報（驗證「盈虧比 > 勝率」）**：獵人 B 順住做 38.8% +13/筆（平均 R 2.61）→ 鏡像反做勝率升到 **60.9%**，但每筆照輸 13–16 點，因為盈虧比塌到 **0.38R**。要反做必須用 `fresh`（重推止損目標、保持 ≥2R），**唔好鏡像**。

⚠️ 統計警告：本輪跑咗約 24 個格子，獵人 B 反做係樣本內揀出嚟嘅結論；佢通過三項額外檢驗（三段全正、兩種反做定義都正、勝率 CI 唔跨 50%），但每段只有 23–37 筆、CI 寬（40.8–77.8%），而且 CFD 分鐘線訊噪比 0.91–0.98 未變。**唯一真正嘅檢驗係由聽日開始紙面前瞻，同時記錄「獵人 B 順向」同「獵人 B 反向」逐日累積。**

完整數字：`獵人浪數與反著做測試_20261124.md`（workspace）。

## 八·8、日內執行層定案：四角色（v4.7，2026-11-24）

用戶定案日內層角色：**動量順做（主）／獵人A順做／獵人B順做／獵人B反做（參考）**，並要求方向判斷同時參考**恆指裂口**與**最近牛熊重貨區**。`briefing/intraday.py` 因此重寫：取消「推倉 vs 唔推倉」兩組統計，改成單一執行規格 ＋ 四個角色。

**執行規格（凍結在 `P30_DEFAULTS`，改任何一個都要同步本節）**：

| 項 | 值 | 依據 |
|---|---|---|
| 切入層 | **5 分鐘**（缺失時降級用 30m 並公開標明，唔准靜默冒充） | 用戶：5m 搵切入 |
| 止損層 | **30 分鐘最近結構位**；太近 → 推到 max(0.6×ATR30, 20 點)；太遠（>2×ATR30）→ 明確唔開單 | 用戶：5m 止損太近（實測 3–14 點俾噪音掃走） |
| 目標 | 30m 結構位；唔夠 **2R** 就用 **2.5R 延伸** | 用戶規則；日內實測 **96% 嘅單都要靠延伸**（257 vs 10 單） |
| 盈虧比門檻 | **<2 唔開單** | 用戶：盈虧比比勝率重要 |
| 掛單有效期 | **只掛當日**，未觸發即取消，翌日重新分析重新掛 | 用戶規格 |
| 觸發後 | 當日達目標 → 推倉（30m 前高/前低減半 → 推保本）平倉；未達 → **可跨日持有**到目標或止損 | 用戶規格 |
| 保守約定 | 同一根內止損優先於目標；每角色每日最多一張單 | 沿用日線層 |
| 動量浪數 | **前 2 浪**（第 3 浪之後唔做） | 日線同日內都有數據支持 |
| 獵人浪數 | **唔設** | 日內實測冇幫助（+27→+26、+14→+12） |

**方向判斷三輸入**（`day_direction()`，每日都列帳）：日線三系統淨表決 ＋ 現貨裂口方向 ＋ 牛熊重貨區攻擊方向（上游 T+1 已披露 → 無前瞻）。輔助層自己有账（`aux_stats`）：裂口先補率／補後延續率／跟隨一日累積點；重貨區命中率／累積點／同日線同向時嘅協同样本。

**✅ 同口徑跨源對照（兩者都用 5m 切入＋60 日滾動窗口＋同一條執行規格）**

| 角色 | 期貨 CFD（Dukascopy） | 現貨指數（Wind） | 係咪一致 |
|---|---|---|---|
| 動量順做 | 25 筆 48.0% +62/筆 PF 2.11 | 13 筆 61.5% **+143/筆 PF 4.39** | ✅ 兩邊都係最好 |
| 獵人A順做 | 121 筆 55.4% +27/筆 PF 1.60 | 51 筆 58.8% +39/筆 PF 1.89 | ✅ 兩邊都正 |
| 獵人B順做 | 105 筆 48.6% +14/筆 PF 1.25 | 67 筆 49.3% +17/筆 PF 1.33 | ✅ 兩邊都最弱 |
| 獵人B反做（fresh） | 95 筆 54.7% +64/筆 PF 2.54 | 63 筆 50.8% +28/筆 PF 1.56 | ✅ 兩邊都好過順做 |
| 獵人B反做（mirror） | — | 68 筆 50.0% +25/筆 PF 1.52 | ✅ 同上 |

即係用戶定案嘅角色排序（**動量順做為主 → 獵人A順做 → 獵人B順做 → 獵人B反做參考**）喺兩個獨立數據源上都成立。延伸目標占比亦一致（現貨 173/184、期貨 257/267 單靠 2.5R 延伸）。

⚠️ **我曾經報錯過一次，教訓要留低**：第一版跨源對照用「現貨 30m 切入／492 日全歷史」去比「期貨 5m 切入／60 日滾動窗口」，得出「現貨側動量 −13.5/筆、獵人B順做最好、反做冇優勢」→ 錯誤結論。真正原因唔係數據源，而係**切入週期同窗口長度都唔同**。對齊之後排名一致。規則：**任何跨源/跨版本對照，先要確認切入週期、可見窗口長度、執行規格三者相同**，否則比較無意義。

剩低嘅樣本量警告仍然有效：現貨側 5m 只有 60 日 → 每角色 13–67 筆；呢個規模足以判方向，不足以判大小（PF 4.39 個 CI 好寬）。

**紙面單台账**（用戶要求「像散戶反指一樣有記錄」）：`intraday.ledger_rows()` 每日寫落 `state["intraday_ledger"]`，欄位 = 當日掛單（角色/方向/入場/止損/目標/盈虧比/目標來源）、仍持有嘅跨日倉、最近成交、四角色累計戰績。

## 八·9、恒指**期貨分鐘線**源可行性（2026-11-24 實測；探測器 scripts/probe_futures_minute.py）

用戶提供 HKFE 官方代碼（HSI／小型 MHI）、東方財富 secid 推測（242.HSI）、QuantConnect 枚舉。實測結論：

| 路 | 結果 | 證據 |
|---|---|---|
| Yahoo 支援期貨分鐘嗎 | ✅ 支援 | ES=F 5m **17,102 根**、NQ=F 17,093 根，instrumentType=FUTURE |
| Yahoo 有冇恒指期貨 | ❌ **冇呢個標嘅** | MHI=F/HSI=F/HI=F/MHI 連**日線都 404**；Yahoo 搜尋端點對「hang seng index futures」只返 ^HSI(INDEX)/ETF，冇任何 FUTURE |
| 新浪 恒指期貨 | ✅ **日線** 2,534 根（getGlobalFuturesDailyKLine?symbol=HSI）；❌ 分鐘 getGlobalFuturesMiniKLine5m/30m 回 「Service not found」 | 本地期貨日線集就係呢條路 |
| 東方財富（妙想 MCP） | ❌ 問「恒生指數期貨 HSI 日K/5分鐘」→ 映射返**指數 HSI.HI**，冇期貨序列 | 搜尋端點對「恒指期货」只返 100.HSI(指數) |
| 東方財富原始 API / 騰訊分鐘線 | ⚠️ **本機判唔死**（push2his.eastmoney.com 有 ProxyError、*.gtimg.cn 全 SSLError＝網絡干預） | 要線上跑 python scripts/probe_futures_minute.py 先至定案 |

**點樣跑探測器（兩個方法，都唔會自動跑）**：
1. 獨立 workflow：Actions → “Probe futures minute sources” → Run workflow（可選把結論發去 Discord；會落 artifact probe-futures-sources.log）。要定期跑就喺該 yml 取消 schedule 註釋。
2. 跟每日簡報一齊跑：Actions → “Daily HK-US Stock Briefing” → Run workflow → probe_sources 揀 yes。呢個步驟 continue-on-error，探測失敗唔會拖垮簡報。
⚠️ 常規每日跑**唔使**開探測：佢會多打 40+ 次外部請求，得返一次性調查用途。

含義：**免費源攞唔到恒指期貨分鐘線**。所以日內層嘅切入層用現貨指數 5m（Yahoo，60 日，實測 4,199 根／每日 70 根／第一根 09:30），期貨側只提供**日線**（新浪，2,534 根）做方向與裂口參考；3 年期貨 CFD 分鐘集（本地）只用嚟做回測形態，並已標明佢訊噪比 0.91–0.98。要真做期貨分鐘級，需要付費源（HKEX Data Hub / Portara CQG / Databento / Kibot）。

## 九、目录结构
```
├── .github/workflows/daily-briefing.yml   # 手动触发（含 briefing_date / collect_only 输入）
├── main.py                                # 入口（--collect-only / --no-llm / --from-data / --date）
├── briefing/
│   ├── config.py                          # 代码/折算/盘后名单/OTC 例外/数据源开关/收盘时刻表
│   ├── sources.py                         # 采集：含 AH 三层、期指、南向历史、CCASS 差分、partial bar 防护
│   ├── timing.py                          # 时窗判定：盘前/盘中/盘后、预测对应交易日、盘后口径 settled/live/stale
│   ├── derived.py                         # 派生指标 + 反转线索 + 四条开盘路径证据骨架（模块 11 的判定输入）
│   ├── prompt.py                          # 11 模块 + 四路径 + 结构化【預測】行（含 intraday/reversal_prob）
│   ├── systems.py                         # v4.3：三系統（量價/動量/纏論）＋三系統綜合；雙均線/VCP 引擎保留但退用
│   │                                      #   參數凍結表 P、規則出處 CITES、走前式重放、勝率/累積點、實盤單追蹤
│   ├── intraday.py                        # v4.2：多週期層（日線方向門 → 30m 切入 → 減半/保本/收市了結）
│   │                                      #   輔助層（現貨裂口 + 牛熊重貨區攻擊方向）與推倉/唔推倉兩組對照
│   ├── render.py                          # 程序生成 7 张表（含派生/路径表）+ 注入 + 6 张 ECharts + 叠加图 option 落 JSON
│   ├── chart_image.py                     # v4.0：调 node 把叠加图渲成 PNG（Discord 图片附件），失败只降级不阻断
│   ├── predict.py                         # 预测落库 / 回填（方向+跳空+路径+反转概率 Brier）/ 命中率统计
│   ├── verify.py                          # 数字溯源（防幻觉，含数值字符串池）+ 数据时点串
│   ├── llm.py / notify.py                 # 模型客户端 / Discord（推送时剥离表格，附件保留；PNG 走 multipart 附件）
├── scripts/probe_sources.py               # 数据源字段探针（--now / --at / --ah-window）
├── scripts/render_chart_png.cjs           # v4.0：echarts SSR 出 SVG → @resvg/resvg-js 转 PNG（不用浏览器）
├── package.json                           # v4.0：只有 echarts + @resvg/resvg-js 两个依赖（node_modules 不入库）
├── tests/                                 # test_parsers / test_render / test_sources / test_offline / run_all
├── output/<日期>/briefing.md|html|data.json|health.json|reasoning.md|chart_overlay.json|chart_overlay.png|chart_overlay.log
├── state/state.json                       # 南向兜底、ccass_prev、predictions、source_streak
└── requirements.txt                       # 已 pin 版本
```

## 十、测试

```bash
python tests/run_all.py     # 4 个离线套件 / 共 318 项断言（解析、渲染、数据源 mock、表格+南向+差分+溯源、五大系統與无前视、30m 多週期與推倉对照）
```

## 十一、版本沿革（线上驱动，v3.4 → v3.8.2）

每一版都对应一次线上运行的问题，不是凭空重构：

- **v3.4**：模块 2 把 10Y>3M 写成「倒挂」→ 程序输出 `rates_curve` 判定与「不得写倒挂」约束；ADR 同口径均值、`path_probs` 五路径自洽复核、`key_signal` 白名单（非盘前窗禁用夜期）、支持/阻力按距离排序。
- **v3.5 / v3.5.1**：Discord 只留结论——程序注入的证据（派生表、反轉線索、口径阈值、五路径骨架）用 `PROGRAM-BLOCK-BEGIN/END` 标记并在推送前切除；补上「今日焦點」「牛熊街貨」两个只取结论段的字段；新增**散户反指胜率**（记录用）。模型在正文夹带的字段路径改在渲染层机械剔除（prompt 屡劝不改）。
- **v3.6**：散户方向改为**三代理投票**（牛熊街货占比 / 南向 / 杠反 ETF），≥2 张正式票同向才记方向；新增杠反 ETF 采集（腾讯行情尾部带「已发行单位 + 每单位净值」→ 落 `state` 做份额差分；未就绪前只用成交额放量做**观察**，不计入正式票）。
- **v3.6.1**：Discord 的「開盤路徑」字段改为程序解析优先、永远存在（缺失也有占位说明）并排到最前；Embed 总长压到 3800 以内（Discord 单 embed 上限 4096）。
- **v3.7**：模型输出被 max_tokens 截断（那次只剩模块 1–3、`【預測】` 行也没了）→ 检测 `finish_reason=length`/缺模块后**自动补全续写**一轮；路径剔除支持中文段与下标（`sectors.科技.regular_close`、`megacap[0].pct`）；`*` 列表符统一成 `-`；修 `hsi_history` 缺失时派生层 UnboundLocalError。
- **v3.8**：`【預測】` 行残缺（prob/reversal/osc/base 全空）→ 先由 `path_probs` 程序补齐，仍缺则**追问一次**只重发该行；`intraday` 键名统一（此前 Discord 路径行与自洽复核读不到）；`gap_range=+80~+220` 带正号解析；`data.json` 生成后回写；牛熊街货 T+1 未更新标注；CCASS 表带股票中文名（治 00939 被写成「中行」）。
- **v3.8.1**：按用户要求 **FRED 不再默认调用**（Runner 上必超时），利率默认只走 yfinance；需要 2Y/2s10s 时打开 `RATES_USE_TREASURY=1`（财政部日频 CSV，同为百分点口径；连通性未在 Runner 验证，失败会自动退回 yfinance）。
- **v3.8.2**：容量控制——workflow 上传前只保留最近 20 个交易日产物、artifact 保留 14 天（默认 90 天会让私有仓库的 500MB 存储配额在 2–3 个月内顶满）；`state` 的散户反指记录加裁剪；吸收仓库里自加的 `push2delay` 域名兜底，整包替换不再丢失。
- **v3.9**：牛熊街货分布改为「恒指图上画横线」——每个收回價 100 点档位画一条线（线粗＝张数、张数标在线上）＋该侧张数前三的重货带底色＋**離現價最近的重货档＝攻擊目標**（牛证只看下方、熊证只看上方）。同时修 `bull_heavy`/`bear_heavy` 读的是 `count` 却按 `oi` 取（单带张数一直是 None）。
- **v3.9.2**：按用户要求叠加图给**近 1 年**的阴阳烛（`HSI_HIST_BARS=260`，腾讯 fqkline）＋ `dataZoom` 滑块；走势对比图裁到最近 60 根避免 260 点挤成一团。
- **v3.9.3**：11-09 线上整页图表空白，SSR 复现确认三条根因并全部修掉——① `markArea.data` 必须写成**成对两点** `[[{yAxis:lo},{yAxis:hi}], …]`（旧写法 `{"yAxis":[lo,hi]}` 在 ECharts 5 抛 `Cannot read properties of undefined (reading 'coord')`）；② 所有图表原先在同一段 script 里顺序 init，**一个 setOption 抛错后面全部空白** → 每图独立 IIFE＋try/catch，失败把错误写在框里；③ option 经 `json.dumps` 后 `"formatter": "function(...)"` 只是字符串，会被**当文字打印**（轴上出现 `function(v){…}`）→ `_sanitize_option` 递归清除＋测试断言整页无残留。新增离线体检脚本：`node scripts/check_charts.cjs output/<日期>/briefing.html`（用真实 ECharts 的 SSR 逐个 setOption，输出每个图表画出多少 path/text，有问题 exit 1；ECharts UMD 放在包外 `_echarts/echarts.min.js`，或用 `ECHARTS_UMD` 指定）。CDN 加三级回退（jsDelivr → npmmirror → cdnjs）。
- **v3.9.4**：一年尺度下的可读性微调＋预测口径闭环。①叠加图**默认只显示最近 `HSI_OVERLAY_ZOOM_BARS=120` 根**（滑块/滚轮可拉回整年；260 根全画时每根只有 ~4px，街货线与重货带会被蜡烛压糊）；②重货带高度取 `max(100 点, 纵轴窗口的 2%)`，该侧最厚的一块底色更深（0.18）并加描边，其余 0.11；③街货线线宽 1.2–3.6（攻擊目標 3.6）。④**正文 `【預測】` 行与落库/附录口径统一**：线上实测（run 42780756927）模型第一次写的行残缺（`gap_range` 只剩 `~+200`、后面四个字段空），追问补齐后附录与 `data.json` 用的是完整值，正文却还留着残缺那行，两处数字打架 → `predict.render_line()` 重建规范行、`normalize_line_in_content()` 回写正文（程序推不出的字段明写「程式未能推得：…」，用 `;` 分隔以免污染字段解析）。
  硬事实（SSR `convertToPixel` 实测，1100×520）：一年尺度纵轴区间 5,778 点 → **100 点的档位只有 7.5px 高**，重货带加高后 8.6px；默认窗口内每根蜡烛 ~8px（全览 3.9px）。也就是说一年尺度下街货档位**本质上不可能很厚**，要放大档位只能缩纵轴（近几月的局部图）或在浏览器里放大页面。
- **v3.9.5**：按用户反馈「近的重货区虚线比较重要，但后面的实线太多、挡住字」→ 叠加图**默认只画重货区那几条线**：每侧张数前三的重货档＋兩侧攻擊目標（去重后），加現貨線，其余档位**不画线**，只在脚注逐档给出张数（要看全部档位设 `HSI_OVERLAY_LINE_MODE=all`）。另加**标签避让**：同侧两条标签的垂直距离 < `HSI_OVERLAY_LABEL_MIN_PX=15` 像素时，优先级低的那条只画线不写字（線和張數仍在，并在脚注点名是哪一档），并给每条标签加白底＋细边框（`HSI_OVERLAY_PLOT_PX=432` 用于把价位换算成像素做避让判断）。11-10 真实数据实测（SSR 1100×520）：横线 **21 条 → 7 条**（現貨線＋6 条重货/攻擊目標），带字标签 6 个，相邻线间距由 7.5px 变成 22~45px；`25000-25099`（640 張）因离攻擊目標只有 7.5px 被避让、改由脚注点名；`check_charts.cjs` 8 图 0 问题。
- **v4.0**：回答用户「Discord 的文字讯息可以加上这张恒指连牛熊线的图吗？是什么格式的，截图吗？」——**Discord 文字消息不能内嵌 HTML/JS 图表，也不预览 SVG，图片只有作为附件（PNG）发出去才会在消息里显示**；不是人工截图，而是 runner 上程序渲染。链路：`render.write_overlay_spec()` 把网页里**同一份** option 落成 `output/<日期>/chart_overlay.json`（只改三处：去掉 `dataZoom` 滑块把 260 根全画、`grid` 上沿留白给标题、标题里写死两側攻擊目標结论，让图片离开网页也自解释）→ `scripts/render_chart_png.cjs` 用 **echarts SSR 出 SVG → @resvg/resvg-js 光栅化成 PNG**（1100×520 @2x＝2,200×1,040，83 KB，不下载 Chromium）→ `briefing/chart_image.py` 调用并把 **PNG 放 Discord 附件第一位**（md、html 跟在后面），artifact 里同时留一份。前提两条已写进 workflow（`continue-on-error`）：`actions/setup-node@v4` + `npm install`（新 `package.json` 只有 echarts 5.x 与 `@resvg/resvg-js`）、`sudo apt-get install fonts-noto-cjk`（**不装中文字体 PNG 里中文就是方块**；族名走 `CHART_PNG_CJK_FAMILY`，也可用 `CHART_PNG_FONT_FILES="a.ttf;b.ttf"` 直接喂字体）。实测踩到并修掉的坑：echarts SSR 的 SVG 只在根节点写 `style="background-color:#fff"`，resvg 不认 CSS 背景 → PNG 是**透明底**（实测 473,757/572,000 像素 alpha=0），Discord 深色模式下深灰文字会被糊没 → 脚本在 SVG 首位垫一层 `<rect fill="#FFFFFF">`。所有失败路径都降级为「只发文字＋md/html」，成品小于 `CHART_PNG_MIN_BYTES=20000` 当空白图丢掉。本机端到端实测（echarts 5 UMD + resvg-js + 微软雅黑）出图 83,167 B、中文正常、6 条重货线＋2 条攻擊目標虚线都在；离线测试增至 **250 项**（`tests/test_offline.py`，新增「spec 可解析且无滑块」「没有 node 时返回 None」「workflow 含 setup-node/字体」「`.png` 的 MIME 在附件表里」「图片排附件第一位」）。

- **v4.1**：**用戶要求「把簡報裡現有的技術分析取消，換成新學嘅五套交易系統」**——旧版模块 10「關鍵支持/阻力位」（模型自己講關鍵位、程式只俾一个 derived.ladder）整体退役，换成 `briefing/systems.py` 五套系统 + 综合，每套都要给**做多/做空/觀望、喺邊個位做（入場/止損/目標）、R:R、过往胜率与累积赢输点数**，像散戶反指一样逐日记录与回填。
  - **五套系统各自成线、规则不混用**：① **量價系統**（獵人系統——用戶指定简报输出名叫「量價系統」：全白圖、位置先於方向、**回調只用 61.8**、回調深度 >70% 作废、目標只用延伸 1/1.618/2.618/4.236、R:R≥1.5、支持跌破禁止接货、多条件共鸣计分≥2 才出手，2B 假突破/突破回測/61.8 三种信号的**优先级写死**）② **雙均線系統**（EMA+SMA 20/60/120＋SMA200，按附录 H.3 规范顺序判排列、极差≤2% 判密集、log 回归 g250 判幾點鐘、抵扣价门、加速段不追、密集只做突破埋伏）③ **VCP 系統**（50/200 趋势过滤＋枢纽点＋后半段/前半段波幅≤0.75 收窄＋形态期量能萎缩＋突破放量，不追高 >5%、R:R≥2；做空走镜像的「做空创新低」）④ **動量系統**（只交易已经在动的：20 日新高/新低＋放量、假突破反转、跳空回落；R:R≥2、时间止损 3 根）⑤ **纏論系統**（包含处理→分型→笔（min_bi_len=6≈老筆）→笔中枢 [ZD,ZG]→**三買/三賣**，失效＝收盤重回中枢；背驰三口径并列输出、线段层未实作已声明）。⑥ **五系統綜合**＝≥3 票同向且多于对向才下注，价位取同向系统中位数。
  - **胜率与点数怎么来的（这是能不能审计的关键）**：`walk_forward` 做**走前式重放**——第 i 日只能用 `bars[0..i]`（i 这根已收盘日 K），仓在 i+1 建立；限价单/突破单 3 根内有效；**同一根 K 线内止损与目标都触及一律算止损**；未计手续费滑点。五系统**共用同一个窗口**，否则胜率不可比。另有一层「實盤紙面單」：`state["sys_signals"]` 每日记 6 条（5 系统＋综合），次日用真实日 K 回填（`record_signals/settle_signals/track_stats`），与散戶反指完全同一套路，所以表里「回測」「實盤」两栏分开写、不会互相冒充。
  - **防走样三道闸**：① 参数全冻结在 `systems.P`，信号带 `rule_ids` 回接 `systems.CITES`（课堂原话带堂号＋时间码，机房规则明写「非課堂原話」）；② prompt 硬规则禁止模型新增/改写/重算任何价位、胜率、点数，禁止把「觀望」写成「偏多」，禁止再自行列支持阻力位；③ 新增第 9 张图「五系統累積贏輸點數曲線」（`chart_sys`），Discord 加「🎯 五大技術系統」字段（今日判断＋实盘累计，embed 仍在 4096 内）。
  - **修掉一个真前视偏差**：第一版 ZigZag 在生成时就「把同类 pivot 替换成更极端嘅后一根」，而替换係由**未来**的确认触发 → 第 i 日看到嘅 pivot 集合会随未来变化。改成「`_zigzag` 只顺序吐原始事件（带 confirm），`pivots(i)` 查询时去重」后，测试断言「同一日『只看过去』与『用整段序列回看』结论必须逐字一致」才通过；另加断言「每笔回测单的入场日严格晚于信号日」。
  - **数据层**：`hsi_history` 新增 `HSI_LONG/HSTECH_LONG`（`SYSTEMS_HIST_BARS=900`，腾讯 fqkline 实测可到 2023-03-23）；`prompt._slim()` 把长序列、`systems_appendix`、`systems.*.equity` 剔出模型输入（长序列≈100KB≈3 万 token，模型用不着）。指数无成交量 → 凡用到量能的规则一律用**成交额**（亿港元）代理并在输出里写明。
  - **顺带修**：`render_html` 以前不含文末附录（预测回填／散戶反指只能喺 briefing.md 看到）→ 现在 md 与 html 都渲染；牛熊街貨**单位口径更正**（「相對期指張數」，见八·2）；补回 zip 里丢失的 `.gitignore`（旧测试第 951 行会因此失败）。
  - **测试 251 → 292 项**（新增 41 项：五系统引擎离线可跑、六条线字段完整、entry/stop/target 顺序与 R:R、引用白名单、无前视两条、wide_stop 提醒、方向门与持仓方向匹配、实盘单记录/幂等/触发/未触发/观望不入分母、復跑旧快照拒绝记录（防同 bar 前视）、注入与 PROGRAM-BLOCK、逐日方向記帳三档口径与两方向命中、Discord 字段内容与 4096 上限、prompt 不含 HSI_LONG 且已禁自算位阶、短历史明确降级不给假数字）。`node scripts/check_charts.cjs` 9 图 0 问题。
  - **两种胜率口径都输出（重要）**：`stats_of`＝**落單式**（有入場/止損/目標，≥3 票先至开仓 → 恒指日线上样本极少）；`vote_ledger`＝**逐日方向記帳**（每个有倾向嘅交易日都计，收盘对收盘，同散戶反指同一種統計），按 ≥1/≥2/≥3 票三档给「命中率＋累积点数」，另附每套系统自身嘅逐日数字。表内明写两个口径不可混用。
  - **未做**：缠论线段层（原著特征序列多义，未实现）、日内分钟级信号（本機攞唔到恒指分钟序列，腾讯 mkline 域名解析不通）→ 五系统全部日線級，输出里已写明「日線近似」。

- **v4.8.7（2026-11-30）**：用戶問「冇牛熊證資料，係冇抓到定係咩原因？可唔可以設備用源？」
  - **原因確定：源頭站點遷移，唔係網絡抖動**。`health.json` 顯示 `cbbc: missing`（streak 1）、`cbbc_bands_hist: ok`（但 `fetched_now: 0`，全靠 state 缓存）。日誌两次 `CBBC street unavailable: Expecting value: line 1 column 1 (char 0)`。實測：`cbbc.hangseng.com/*` 而家**全部 301 → `https://www.hangseng.com/warrants/`**，跟住 301 攞返嘅係 153 KB HTML 站殼 → `r.json()` 爆。時間線：11-03→11-27 每期 `ok`，11-30 起 missing（即係週末改版）。
  - **搵返新 endpoint**：新站 page JS `/warrants/home/js/page/cbbc/osMap.js` 入面 `$.getJSON(${window.basePath}/${lang}/data/cbbcBandChart?pricedetails=1&ucode=..&step=10&spread=..&sdate=..)`，`basePath='/warrants'`、`lang='zh-hk'`。新 URL 實測**可用**，字段結構與舊站完全相同（`mainData[].{fr,to,ty,d1..d6,o1..o6}`、`furtherData.{sdate,sumBull,sumBear,udates}`）。⚠️ 新站 **Content-Type 係 `text/html` 但 body 係 JSON** → 判據一律改用「body 開頭係唔係 `{`」，唔准睇 content-type。
  - **備用源（用戶問嘅重點）**：`collect_cbbc_street` 改做**候選 URL 逐一試**（新站 zh-hk → 新站 en → 舊站，邊個 work 用邊個，失敗原因記入 `cbbc_street.attempts` 落 `data.json`）。我同時探過真正獨立嘅免費源，**全部不可用**（有證據）：aastocks 牛熊版塊任何 path 都返同一個 34 KB 攔截頁、etnet 404、中銀國際 404、DBS 502、HKEX 結構性產品統計 page 404、SG 站 SSL 連線失敗。**免費公開源入面「街貨按收回價分帶」呢個口徑基本上只有恒生／發行商一條路**（數據由財經智珠網・港交所資訊服務供給）。
  - **第二層防線改做「自家兜底」**：成功時把完整街貨（含六日趨勢、占比、重貨帶）存落 `state["cbbc_last"]`；全組源失效時退回**上一個成功日**嘅值，`status=stale` ＋ `stale_age_days`，超過 `CBBC_STALE_MAX_DAYS=3` 日先照樣报 missing。stale 時：模組 9 照寫但每處掛數據日、圖上面直接標題「⚠️ 源本期取唔到：以下為數據日 X 嘅最近可用值」、疊加圖照畫、散戶反指嗰票標明數據日、頭部提示講「用緊上一個成功日」而唔係「暫缺」。**唔准**用陈旧值扮當日值（約束寫落 prompt，同防幻覺紀律一樣）。
  - **順手修一個成本炸彈**：`collect_cbbc_bands_history` 之前逐日重試；改版當日 3 個 URL × 60 日 = 180 個請求。而家連隨兩個失敗即停手，其餘日標「源連續失效，本期唔再重試」。
  - **可選下一步（未做，等用戶拍板）**：新站 JSON 每檔都帶 `recom[]`（實際產品街貨 `os`、發行商、溢價、對沖比），可以用佢做**第二口徑互證**（「相對期指張數」vs「實際未到期張數」），兩套口徑打架時標記——呢個係自建備用，唔依賴外部源。
  - 測試 538 → **550 項全過**（新增 12 項：content-type 係 html 都要食 JSON、第一個試新站 path、留 `source_url`、HTML 站殼時試齊三個並記錄原因、退回缓存標 stale＋數據日、太旧照樣 missing、回看歷史連隨兩敗即停、stale 時頭部提示唔講「暫缺」、stale 時疊加圖照畫、prompt 分清 ok/stale/missing、derived 喺反指票上標數據日）。本地對新站**線上實測**：`sdate=2026-11-30` → 數據日 2026-11-27、牛 46.1%：熊 53.9%、牛證重貨帶 21800-21899（908.5）、熊證重貨帶 23200-23299（594.8）。
- **v4.8.6（2026-11-26）**：用戶提出倉庫體積＋冪等三點，逐條核對後**全部屬實**，並順手揪出兩個分析 bug。
  - **核對結果**：`data.json` 716 KB（日內層開住 1,613 KB）、每期 output 合計 **976 KB**、一年 ≈ **350 MB** 全部入 git → 用戶估計嘅 200–400 MB 正確；README 舊寫嘅「≈550KB」係 v4.2 時代數字，已更正（見第八節）。倉庫根目錄確實有一份 39 KB 帶日期嘅回測 md，每跑一次多一份。
  - **data.json 兩檔制**：commit 份改做**精簡版**（剔 `*_LONG`／`hsi_30m.bars`／`hsi_5m.bars`／`cbbc_bands_hist.by_date`，並喺檔內寫明完整版喺邊），完整版落 `data_full.json.gz`（gzip 後比精簡版仲細）並喺 `.gitignore` 排走 → **artifact 有、git 冇**。`--from-data` 自動改用完整版，所以回測／復現能力零損失（每日 commit 976 KB → ≈250 KB）。
  - `chart_overlay.png`（75 KB／日）排走 git；`chart_overlay.json`（19 KB，圖嘅可復現規格）**保留**，本地可重畫。
  - `SYSTEMS_ON=0` 且 `INTRA_ON=0` → **唔再請求 900 根長序列**（`hsi_history` 細返 230 KB／日，都慳一次騰訊 fqkline 請求）。
  - 回測報告預設輸出改做 `docs/hkex_iv_backtest_<freq>.md`（固定檔名、覆蓋），根目錄嗰份搬咗入 `docs/`。
  - **冪等（重跑污染統計）**：`sys_signals`／`_append_ledger`／`southbound_history`／`ccass_prev`／`li_etf_prev` 本来就有按日去重，但三處冇：① `retail_signals` 每次 run 都 append → 線上 artifact 45630745154 出現**三條「信號日 11-25 → 目標 11-26」**，反指勝率會把同一日計多次 → 改 `_push_signal()` 按日覆蓋；② `predictions` 同樣 append → 改按日覆蓋（回填勝率唔重複計）；③ `_streaks()` 每次 run 喺上一個 streak 上面 +1 → 手動重跑三次就會誤報「已連續 3 期缺數」→ 記住當日開工前基線（`state["streak_base"]`／`streak_date`），同日重跑用基線重算。
  - **Bug 1（分析窗口偏一日）**：`optionspos._spot_on()` 用嚴格 `<`，結果表格標籤寫「同期恒指現貨（2026-11-13 → 2026-11-20）」但實際取嘅係 **11-12／11-19** 嘅收市（真值 23,637.6／22,410.8，報出嘅係 24,008.55／22,841.62，−4.86% 應為 −5.19%）。披露週期末收市喺撰寫時早已公開，用佢唔構成前瞻 → 改 `<=`。
  - **Bug 2（分位計入自身）**：`_pct_rank` 把当期值擺入分母 → 最新值至少 1/n、最高永遠報 100%（讀者會解讀成「歷史最高」）→ 分母改做「之前 N 個觀測」，表內標明「分位唔計自身」。
  - **Bug 3（期貨 OI 用咗未收市嗰行）**：新浪會把夜盤歸到下一合約日，盤前採集時最後一行係**進行中** session（實測 11-26 行 position 95,850／107,669 而嗰日未收市）→ ΔOI 與分位改只用**已結算行**，進行中行另外報 `oi_live` ＋ `live_note`。
  - 測試 526 → **538 項全過**（新增 12 項：精簡版剔走清單與標註、兩份快照都寫得出、gz 比精簡版細、`--from-data` 自動用完整版、長序列按開關跳過、streak 同日冪等與換日累計、retail_signals 按日覆蓋、`_spot_on` 用 `<=`、分位唔計自身、`as_of` 剔進行中行、報告改 docs 固定檔名）。
- **v4.8.5（2026-11-26）**：線上 artifact（45757805548）確認 v4.8.4 生效（`intraday: off`、日內層內容喺正文與附錄**零殘留**、期權四項必寫內容都出齊、`iv_daily.csv` 已開始累積 → 分位序列 172→175 點），本版修四處線上發現嘅瑕疵。
  - **正文出現反引號欄位名**：模型寫「4 週顯著上升 +6.8%（`atm_chg_4w`）…（`rv20`）…（`iv_minus_rv`）…（`quadrant`）」呢類裸字段名。舊 `_strip_field_paths` 只識「有 `.` 嘅路徑」同「`key=數字/布林`」，呢啲全部漏走；而 `` `roll_suspect=持倉量單日 +95% → 主連換月跳變…` `` 更被舊規則**刪到第一個空格**，留低殘缺句（「基差 +14.48 點， 僅供參考**」）。→ 新增兩條：反引號包住嘅**純 ASCII** token 一律剔走（含中文嘅反引號唔郁）；`` `key=中文說明` `` 只刪 `key=`、留低說明。實測：「4 週顯著上升 +6.8%，IV 較 20 日已實現波動 21.24%溢價 3.64%」同「**持倉量單日 +95% → 主連換月跳變，唔准當真加倉**」。prompt 同時加硬規則：正文唔准出現欄位名，要講就用中文口徑。
  - **CCASS 表跌入附錄**：v4.8 退用 CCASS 時刪咗注入鍵，v4.8.1 重新開啟卻忘記加返 → `### CCASS` 又出現喺「未能插入對應模組」附錄，模組 8 正文得返模型自己嘅講法。→ `_INJECT_KEYS` 補 `("CCASS", ["CCASS"])`。
  - **`ccass_diff.status = same_date` 被講成「CCASS 未取到」**：線上嗰次 `ccass: ok`（快照日 2026-11-25）但差分係 same_date（披露滯後 T+1），正文卻寫「本期 CCASS 未取到」→ 同 health 矛盾。→ prompt 模組 8 改做**三種**分支：`ok`（講 moved 差分）／`same_date`（講「快照已取到但與上期同一日 → 無差分」，可引用靜態托管結構但唔准推方向）／源失敗（照抄 note）。
  - **產品中文名擺錯**：模型寫「PHS（小恒指）…MHI（微恒指）」，實際 PHS＝恒指期貨期權、MHI＝小恒指期權。→ prompt 寫死五個代碼嘅中文名並禁止自行翻譯。
  - **`hsi_5m` 誤報 missing**：INTRA_ON=0 之後 5m 唔再採集，health 卻記 `missing`（streak 1）→ 連跑三日會觸發誤告警。→ 開關關咗就返 `off`。
  - 測試 517 → **526 項全過**（新增 9 項：裸字段名剔走但留低數字單位、`key=說明` 只刪 key、中文反引號唔郁、CCASS 注入鍵與插入位置、hsi_5m 返 off、prompt 有 same_date 分支、產品中文名寫死、禁止反引號欄位名）。
- **v4.8.4（2026-11-26）**：線上 artifact（45661092989）確認 v4.8.3 全部生效（`ccass: ok`、`options_pos: ok`、`futures_oi: ok`、三系統／動量／纏論字眼喺正文**零殘留**），本版跟用戶三項要求收尾。
  - **日內執行層全部退出簡報＋Discord**（用戶指住 10D 表／四角色戰績／出手率診斷／方向輸入有賬／附錄逐筆重放單講「這些還在，應該要取消了吧」＋「discord這個訊息也不要了」）：新增 `INTRA_ON`（預設 0）→ 唔再算 intraday、唔出 10D 表、唔出附錄重放單、Discord 字段移除；`5m` 採集一併停（慳 runner 時間）。⚠️ **30m 照舊採集**：牛熊檔位快照嘅交易日曆（`band_days`）係由 30m session 推出，連 30m 一齊關會斷咗 `cbbc_bands_hist` 累積與疊加圖檔位線。引擎與測試全部保留，`INTRA_ON=1` 可整體恢復（包括 `state["intraday_ledger"]` 續記）。prompt 資料字典改做明確禁止：唔准出現日內層內容、角色名（動量順做／獵人A／獵人B）或嗰套勝率點數。
  - **期權／期貨摘要由程序生成並落 Discord**（用戶：新增嘅分析個總結應該要有簡要文字信息到 discord）：`optionspos.digest_short()` 一句講齊，`notify._build_embed(..., data=...)` 直接用佢，**唔再靠正則喺模型正文撈**（模型寫幾長都唔影響字段）。線上數據實測輸出（166 字）：`恒指期貨 IV 24.9%（分位 88%）｜騰訊期權 IV 45.3%（分位 98%）｜阿里期權 IV 56.2%（分位 95%）｜4 週 +6.8｜IV−已實現 +3.6pp｜大戶上週 跌市增倉（長 +18.9%／短 +18.6%、淨差 +723 張）｜期貨 OI 95,850 張（分位 28%、5 日 +77,762⚠️換月）`。字段標籤標明「狀態非訊號」。
  - **Discord 文字精簡**（用戶：discord文字信息盡量精簡、隔夜美股與盤後／宏觀與資產可以縮短）：章節字段由「全部均分同一 cap」改做**逐章節上限**（隔夜美股與盤後 300／宏觀與資產 260／今日焦點 300／牛熊街貨 300／開盤預測總結 520——決策最相關嘅保留最多字）；散戶反指字段 600 → 260 字。
  - 測試 510 → **517 項全過**（新增：INTRA_ON 預設 0、prompt 唔再教讀 intraday 且禁止角色名、`digest_short` 內容與長度上限、Discord 字段用程序摘要而唔係搬正文、章節各自上限、embed 總長仍喺 4096 之內；並把兩條「Discord 要有日內字段」舊斷言反轉做「唔准出現」）。
- **v4.8.3（2026-11-25）**：線上 artifact（45630745154）反饋三件事：三系統殘留、期權期貨冇分析、CCASS 措留。
  - **三系統殘留根因搵到，而且係幻覺來源**：`SYSTEMS_ON=0` 之後 `data.json` 已經冇 `systems` 鍵，但 `prompt.py` 模組 10 嘅**舊指引塊（12 行）仲喺度**——照樣要求「每個系統寫六件事」「最後必須有三系統綜合一段」，資料字典仲解釋 `systems.*` 點讀。結果模型**自己編了價位**：正文寫「量價系統做空，入場 21,966／止損 22,046／目標 21,736／R:R 2.5」，而 22,046 喺 data.json 只出現一次（30m bar high）、21,736 根本唔存在。→ 刪走成塊指引＋資料字典嘅 `systems` 描述，改做期權/持倉解讀規則，並白名單式禁止「量價系統／動量系統／纏論系統／三系統綜合／票數／入場止損目標」。`notify._build_embed` 嘅三系統字段同時改做 `config.SYSTEMS_ON` 閘控（之前靠正則碰運氣，正文有殘留就會誤抓）。
  - **附錄空標題＋10D 注入位置錯**：三系統退用後 `tables["系統"]` 得返 10D 內容，但「系統」唔喺 `_INJECT_KEYS` → 10D 永遠跌入「未能插入對應模組」附錄，模型喺模組 10 睇唔到張表，就寫出「本期無 30 分鐘數據（為空）」——同 `health.hsi_30m: ok` 直接矛盾。→ 改用「日內」鍵並注入模組 11；prompt 明確：`hsi_30m/hsi_5m` 為 ok 時唔准寫「無 30 分鐘數據」，今日無掛單要寫「冇訊號＝唔做」。
  - **期權與期貨持倉加咗程式側分析**（用戶：有數冇分析）。`optionspos._analysis()` 機械算好再注入：ATM IV **歷史分位**（RP006 每週種子 172 點，2024-01-05→2026-11-25）、歷史中位、4 週 IV 變化、4 週 Skew 變化、**20 日已實現波動與 IV−已實現**（恒指系數產品先計）、參與者長/短倉合計張數與增減、**淨差（長−短）**、由佔比推導嘅**市場總 OI**（兩側互證）、同期恒指現貨變化、**持倉量×價格象限**。線上重放：恒指 ATM IV 24.88% → 分位 **88.0%**（中位 19.66%）、騰訊 45.27% → **97.7%**、阿里 56.15% → **94.8%**；IV−20 日已實現 **+3.64pp**；上週 Top10 長倉 +24,525 張／短倉 +23,802 張、淨差 +723 張、市場 OI ≈170,646 張、同期現貨 −4.86% → 象限**跌市增倉**。
  - **恒指期貨持倉量（OI）其實有免費日線**：`sources.collect_futures_oi()` 用新浪 `GlobalFuturesService.getGlobalFuturesDailyKLine?symbol=HSI` 嘅 `position` 欄。互證：與本地 `恒指期貨_日K線_2016-2026.xlsx`（同樣新浪主連）**2,529 個重疊日收盤價 100% 相同、position 100% 相同**；`position` 自 **2021-03-12** 起先有值（2016–2021 全部 0）→ 可用 1,449 個交易日，呢個係硬限制。模組 4 嘅「持倉量(OI) 無確認的免費字段，本期暫缺」改做實際數字＋ΔOI1/5/20＋分位＋象限。⚠️ 主連係**拼接**序列：實測 11-24→11-25 position 27,519→55,183→95,850（換月跳變），程式對單日 |ΔOI|>25% 自動標「疑換月，唔准當真加倉」。
  - **順帶更正一個欄位錯標**：新浪 `hf_` 即時報價嘅 `f[9]` 一直俾我哋當成交量用，實測佢係**持倉量**（`hf_HSI` f[9]=95,850 == 日線 `position`=95,850，而嗰日 `volume`=8,429）→ `parse_hf` 改名 `open_interest`（ES/NQ 呢欄係 0，代表源唔提供，唔係「無成交」）。
  - **兩項回測結論寫落表入面，模型抹唔走**（`verdicts`）：① 期貨持倉量加減倉 1,398 日，ΔOI 對 1/7/20/60 日 IC 全部 |IC|≤0.035、五分位唔單調 → 冇邊際；② 期權 IV／Skew 用**每週取樣重跑**（`backtest_hkex_iv.py --freq we`，151 個樣本日、n≈150，比之前月尾 35 觀測多 4 倍）：80 個檢定 **0 個** 95% block-bootstrap 區間唔跨 0（純隨機已預計 ~4 個假陽性），最大 |IC|=0.52（阿里 ATM IV×60 日）但 CI [−0.36, 0.37] → 同樣冇邊際。所以呢啲指標一律標為**狀態描述**。
  - **CCASS 措留更正**：線上嗰次係**源失敗**（`health.ccass: missing`、streak 1、note「CCASS 搜索未返回結果（可能被網絡攔截）」），唔係「新方法取不到 CCASS 檔」；但 prompt 模組 8 標題仲寫「（v4.8 已退用）」→ 報告就出現「模組已退用」同「數據暫缺」兩個互相矛盾嘅講法。→ 標題改返正常，指引改做**按 status 分支**（ok 就逐隻講增減倉帶參與者 ID；missing 就照抄 note 並禁止把源失敗講成模組移除）；`collect_ccass` 加重試（首頁令牌 3 次、單隻搜索 2 次，受 120s deadline 管）。本地實測五隻全部 status ok。
  - **歷史累積補返條路**：每日 workflow 之前只 commit `output/` 同 `state/`，`options_data/` 完全冇入庫 → 參與者持倉永遠得返兩週、IV 分位永遠靠種子。→ 新增**派生檔** `options_data/hkex/iv_daily.csv`（一行＝一底層一交易日，~200B；原始 RP006 檔 2.5MB/日已喺 `.gitignore` 排走）＋ commit `participant_oi.json`；`backtest_data/hkex_iv_weekly.json`（109KB 每週 IV 種子，`scripts/build_iv_seed.py` 從回測落檔壓出）設為 `.gitignore` 例外並隨 zip 交付。
  - health 新增 `options_pos`／`futures_oi` 兩個鍵（之前只喺 data.json 睇到，streak 告警覆蓋唔到）。測試合計 **510 項全過**（test_offline 383／test_parsers 68／test_render 24／test_sources 35；本版新增 16 項：position=0 唔准入序列、ΔOI/分位/象限可復算、換月跳變標記、`parse_hf` 欄位更正、IV 分位與 IV−已實現、可疑標記要傳到分位表、參與者合計與淨差、回測結論必須入表、iv_daily.csv 讀寫、種子與日頻合併去重、10D 改鍵並注入模組 11、prompt 唔再要求三系統、Discord 字段閘控）。

- **v4.8.1（2026-11-25）**：CCASS 重新開啟＋移除贏輸點數圖表。
  - **CCASS 實測而家攏到數**（`collect_ccass` status ok、五隻全部有 top 10 參與者連持股數與占比）→ 之前失敗係網絡抖動而唔係源壞咗，所以重新開啟 `CCASS_ON=1`，**唔引入第三方付费源**：hkfdb 要 hkfdb.net 嘅 authToken（無 token 回 `{State:400, Content:Token Error}`）；wmshare 1.18.0 源碼入面**冇任何 ccass 函數**（宣稱嘅 `cli.intl.query_ccass` 唔存在）。
  - watch list 改做用戶指定五隻：00700 騰訊／09988 阿里／00941 中移動／00005 匯豐／02800 盈富基金（實測 02800 都攏到，第一名 HSBC 24.96%）。真正嘅「增減倉」信號仍然靠 `ccass_diff` 兩日快照差分。
  - **移除「三系統＋綜合累積贏輸點數」圖表**：HTML 個 `chart_sys` 圖框同 render 入面成個圖9 產生塊都刪走（之前 `SYSTEMS_ON=0` 時佢會畫一張『本期不可用』嘅空圖，留低一個冇意義嘅標題）。引擎保留俾日內層用，但唔再畫呢條曲線。
- **v4.8（2026-11-25）**：**簡報結構調整**（用戶指定）。
  - **三系統技術分析（模組 10）預設退出簡報**：`SYSTEMS_ON` 預設改 0。引擎**保留**做內部用途——日內執行層 10D 嘅四角色仍然靠動量／量價引擎搵 setup。`_INJECT_KEYS` 移除「系統」注入鍵；`MODULE_TITLE_KEYS` 移除該節；prompt 指引標明退用並禁止模型輸出。
  - **CCASS 核心權重持倉（模組 8）移除**：`CCASS_ON` 預設 0。原因：新學嘅 HKEX 方法攞唔到 CCASS 檔（衍生品條路冇 CCASS、猜嘅 5 條 CCASS 路徑全 404），而舊表單源實測常「無法獲取 CCASS 表單令牌／搜索未返回結果」。
  - **日內層 10D 方向輸入改做三票多數**：日線動量（20 日回報符號，|r|<0.5% 當觀望）＋恆指裂口＋牛熊重貨區。教訓：頭一版改成「只有日線動量一票決定」之後，最後一日 daily_side=None → 四角色全部零掛單；用戶原設計係「裂口同牛熊**作為方向判斷**」，所以三者應投票而唔係只做標記。⚠️ **日內層統計口徑改變**，之前用三系統 gates 嘅記錄唔能同新口徑混比。
  - 新增**模組 11 期權與大戶持倉**：`briefing/hkexdata.py`（取數庫層）＋ `briefing/optionspos.py`（報告層，table/digest/appendix）。表格由程序機械產生並注入（`tables["期權"]`），模型只准解讀；Discord 加「🧩 期權與大戶持倉」字段。
  - **HKEX 採集并入每日簡報**（用戶要求唔另設排程）：`sources.collect_hkex_options()` 喺 `collect_all` 尾段執行，失敗只記 status、唔阻簡報出街。`HKEX_OPT_ON`/`HKEX_OPT_DAYS`/`HKEX_OPT_UNDERLYINGS` 可控。
  - 新增 8 項測試（三系統唔再注入、期權表要出 ATM IV、要帶三個硬限制、方向性讀法只用「長−短」、注入位置、PROGRAM-BLOCK 標記保留等）。測試 398 → **402 項**。
- **v4.7.8（2026-11-25）**：HKEX 兩條路落地（用戶要求先做 1 同 2）。
  - 新增 `scripts/collect_hkex_participant_oi.py`（路 B，真 OI）：拆「Top 10 Exchange Participants' Long / Short Open Interest + Turnover」四張表 → 落 `options_data/hkex/participant_oi.json` → 印逐參與者加減倉。實測 2026-11-16→11-20 週：Top10 長倉 129,739→154,264 張（+18.9%）、佔市場 89.5%→90.4%；Participant 1 長倉 20.65%→**26.98%**（+6.33pp）同短倉 24.97%→**29.38%**（+4.41pp）**同時擴大** → 判讀係倉位規模擴大（做市／對沖），**唔係方向性睇多**。頁面只渲染最新兩週、冇週參數、冇 archive → **唔係歷史庫，要每週向前累積**。
  - 新增 `scripts/analyze_hkex_iv.py`（路 A）：ATM IV／IV smile／skew／期限結構／跨底層對比／IV 日變化。實測 5 日（2026-11-18→11-24）：恒指 HSI ATM IV **24.62%**（5 日 19.3→24.6，+5.28 點）、恒指期貨期權 PHS 22.97%、小恒指 MHI 21.58%、騰訊 TCH **43.03%**、阿里 ALB **55.26%**（5 日 −12.67 點）。Skew：TCH +1.48（標準口径，put 37／call 22）、ALB +0.19（標準口径）、HSI +4.84／PHS +3.71／MHI +6.74（退化口径，未分 call/put）。
  - 參考價來源分三級並標明：個股用 `SP` 行、指數用同期貨行（`HSIX6` = 22,371）、PHS 用別名 HSI。加咗**指數參考價互證**：發現 MHI 22,808 vs HSI 22,371 差 **1.95%** → 同一指數嘅期貨唔應該差咁多，即判「口径可疑」（好可能 `X` 唔係近月碼），MHI 嘅 ATM IV／Skew 唔准入結論。
  - 新增技能 `hkex-derivatives-data`（本機 `Strata working place/`）：兩條可用路、產品碼與行數表、11 欄定義、端點發現方法（robots/sitemap/菜单/檔名模式，唔好猜 URL）、6 條紅線、已否定方案清單。
  - workflow 加多兩步（而家 14 步）：參與者 OI 採集＋IV 面分析；artifact 收 `hkex-participant.log`/`hkex-iv.log`。
- **v4.7.7（2026-11-25）**：**HKEX 免費官方衍生品檔打通**（用戶提議 hkex-tools 一路追落去）。
  - 用戶提議嘅 `hkex-tools` 實測**唔可用**：PyPI 0.0.1 依賴唔存在嘅 `datatime` → 正常安裝失敗；`--no-deps` 裝到後發現佢**唔抓數**、只解析本地 `hsif/hhif/dqe` 定寬檔，而且 `open_file()` 冇 self 參數卻引用 self → 一叫就 NameError。`hkex-filing-scraper` 2.4.3 裝到，但佢打嘅係 `www1.hkexnews.hk`（披露易監管文件），同衍生品 OI 無關。
  - 改用 **robots.txt／sitemap 發現路徑**（唔再猜 URL）→ 搵到真正入口並實測落得檔：
    `https://www.hkex.com.hk/eng/market/rm/rm_dcrm/riskdata/srprices/RP006_YYMMDD.zip`
    每日一份、命名可推、免費。2026-11-24 嗰份 2.96 MB，內含 `_f.raw`（期貨＋指數期權 14,100 行）同 `_o.raw`（個股期權 96,832 行）。產品覆蓋：HSI 恒指期貨與期權 2,092、PSE1 恒指期貨期權 1,922、MHI 小恒指 864、WK1 週度恒指期權 469、HHI/PSE2、PSE3/HSTECH、RMB、MSCI；個股期權 SOM 72,348＋SOM2 18,807＋WSO 2,972 → **騰訊 TCH 1,171 行、阿里 ALB 1,203 行**。
  - 欄位 11 個：record type／合約代碼／產品碼／產品說明／底層碼／底層說明／貨幣／上期結算價／本期結算價／變動／**隱含波動率**。官方頁寫明「contains day-end settlement price and **implied volatility**」→ **呢個檔冇 OI**（我一度以為最後欄係 OI，用「92% 非整數、範圍 0–826」＋官方說明否定咗）。
  - 深度（HEAD 探測）：2026-11-24／2026-10-01／2026-07-01／2026-01-02／2025-10-02／2024-01-02 全部 200；2023-01-04 404 → 大約 2024 年起。
  - 另搵到真正嘅**大戶持倉**數據（免費、伺服器端渲染）：`Market-Data/Statistics/Derivatives-Market/Market-Share-Data-on-HSI-Futures` 含「Top 10 Exchange Participants' **Long Open Interest** (Contracts, End-period)」＋Short OI＋佔市場 OI 比例＋逐參與者占比。2026-11-16→11-20 兩週：Top10 長倉 129,739→154,264 張、佔市場 89.50%→90.40%；Participant 1 長倉 20.65%→**26.98%**、Participant 10 5.34%→3.03%。呢個先係「大戶增減倉」，但只到參與者層級、每週、恒指期貨。
  - 新增 `scripts/collect_hkex_derivatives.py`（落檔→解壓→解析→按底層過濾→落 JSON；可續跑）。實測兩日：HSI 2,078／PHS 1,922／TCH 1,088／ALB 1,120 個期權系列，IV 中位 恒指 22.8%／騰訊 39.6%／阿里 50.7%。call/put 用**內在價值擬合推導**（官方 File Format 規格檔俾 JS 擋住），輸出標 `cp_basis`，擬合平手就留 None，唔准硬分類。
  - workflow 加多一步「Collect HKEX official derivatives files」（而家 12 步），artifact 收 `options_data/hkex/` 同 `hkex-files.log`。
- **v4.7.6（2026-11-25）**：線上期權 artifact 嘅**品質判定**＋**HKEX 報告探測器**。
  - 線上 workflow 確實抓到嘢（BABA 鏈 13 個到期日／1,321 張合約、KWEB 13／672），但**同合約直比之後判定 Yahoo 嘅 OI 唔可用**：AV 2026-11-20 對 `BABA261218P00050000` 報 OI **8,030**，Yahoo 2026-11-25 報 **0**；`P00055000` AV 4,221 vs Yahoo 0。全鏈只有 **5%** 合約有非零 OI。我上一版講「加 --all-expirations 之後 OI 有真值」係錯，已更正。
  - `snapshot_option_chains.py` 加 **OI 覆蓋率健康檢查**（`oi_nonzero_coverage`／`oi_reliable`，<30% 就標記 wall/PCR 為「疑似」並印出直比證據）；修**到期日重複** bug（線上 artifact 見 2026-11-27 出現兩次：預設返回嗰個到期日俾 `--all-expirations` 再加入一次）。
  - 新增 `scripts/probe_hkex_reports.py`（用 robots.txt/sitemap 發現 HKEX 而家真正嘅報告路徑，唔再猜 URL）並接入 workflow。用戶提議嘅 `hkex-tools` 已實測**唔可用**：PyPI 0.0.1 依賴一個唔存在嘅包 `datatime` → 正常安裝直接失敗；`--no-deps` 裝到後睇源碼，佢**唔抓數**，只解析你自己落返嚟嘅定寬文字報告（`hsif`/`hhif`/`dqe`），而且 `open_file()` 冇 self 參數卻引用 self → 一叫就 NameError。openhkex 0.1.0 喺 PyPI 有列但本機 pip 俾代理/SSL 干預，要線上再試。
- **v4.7.5（2026-11-25）**：**獨立期權數據 workflow**（用戶要求先線上跑一次）。
  - 新增 `.github/workflows/options-fetch.yml`（10 步、`workflow_dispatch` 7 個輸入）：探測源 → **每日 snapshot 當前期權鏈**（Yahoo，唔使 key）→ 有 `ALPHAVANTAGE_KEY` 就補歷史 PCR／Volume-OI／鏈 → 摘要 → artifact → **commit 返 `options_data/`** 使下次可續跑。免費層 25 次/日 → `--max-calls` 預設 20。
  - 新增 `scripts/snapshot_option_chains.py`：抓鏈並算 PCR(OI)／PCR(vol)／call wall／put wall／top5 行使價／到牆距離；按日期去重可重跑。
  - **實測更正（我頭一版判錯）**：Yahoo v7 預設只返回**最近一個到期日**，而嗰個係最新週權、OI 未落數 → 睇落 73 張合約得 1 張非零，我一度誤判「OI 欄位已廢」。加 `--all-expirations` 逐個到期日抓之後 OI 有真值：BABA call 2,277／put 4,092、PCR(OI) **1.80**、call wall 270（+218%）、put wall 25（−70%）。腳本保留 OI 健康檢查：全部 0 就標 `oi_available=false` 並留 null，**唔准把 0 當真持倉**。
  - `fetch_options_history.py` 加 `--max-calls`/`--outdir`（呼叫預算用盡會印「由邊日續」）；`backtest_options_effect.py` 加 `--datadir` 並支援讀自己 snapshot 累積嘅序列（日數唔夠 20/60 日前瞻時明確拒絕出結論）。
  - 本機網絡測試期間被干預（Yahoo v8 返 403、連線被重置）→ 最終驗證要靠線上跑。
- **v4.7.4（2026-11-25）**：**恒指期貨持倉量回測** ＋ **期權回測管線**（用戶要求）。
  - 新增 `scripts/backtest_futures_oi.py`：ΔOI 1/5/20 日、四象限（升市增倉／升市減倉／跌市增倉／跌市減倉）、ΔOI 五分位、IC(Spearman)，前瞻 1/7/20/60 個交易日；重疊窗口用 **block bootstrap** 算 CI。結果（2021-03-12→2026-11-19，1,398 日）：**全部 |IC| ≤ 0.035、五分位唔單調、組別差異全跨零** → 持倉量唔適合做恒指方向訊號。「跌市增倉」7/20 日方向一致（−0.22%／−0.58%）但 n=437、σ=6.4%，偵測 0.5pp 需 ~1,280 觀測 → 統計功率不足。
  - 新增 `scripts/fetch_options_history.py`（Alpha Vantage 日頻 PCR 2008+、Volume/OI 比、指定日完整期權鏈；可續跑、缺日記 null）與 `scripts/backtest_options_effect.py`（PCR 水平／變化／z、V-OI、call wall／put wall 距離 → 前瞻 1/7/20/60 日，同一套 block bootstrap 紀律）。冒煙測試：BABA／KWEB 各 2,513 日價格已備，缺期權檔時明確報缺、唔冒充。
  - 新增 `scripts/probe_options_sources.py`：實測確認 Yahoo 對 `^HSI`/`0700.HK`/`9988.HK`/`TCEHY` 全部 **0 個到期日**（http 200＋crumb 有效）→ Yahoo 冇港股期權；Alpha Vantage 只支持美股（`0700.HK` 回 Invalid symbol）；妙想／東方財富冇 HKEX 期權序列。
  - 確認每日 workflow **冇抓任何期權數據**（`health.json`/`data.json` 無期權鍵）。
- **v4.7.3（2026-11-24）**：修**30m 止損地板用法 bug**（用戶指出線上張單「止損 22,865 唔係前高、離好遠」而發現）。
  - 舊寫法把地板當**候選過濾**（`price > entry + floor`）→ 最近嘅結構高點（離 entry 41–50 點、略細於 0.6×ATR30=56.8）被剔走，跳去 478 點之外嘅下一個高點 → 一單風險 23,900 港元/張。
  - 改成：先揀**最近**結構位；距離不足地板就**推到 entry±floor**；最近結構位超過 `stop_cap_atr=2.0`×ATR30 → **明確拒絕**並計入新欄「止損太遠被拒」（拒絕要見帳，唔准同「無結構位」混做一堆）。
  - 同一單修正後：止損 22,443（56.8 點＝0.6×ATR30）／目標 22,244（2.5R 延伸）／每張風險 **2,840 港元**（舊版 478 點＝23,900 港元）。
  - 新增 6 項回歸測試（止損距離必須 ≥地板、≤2×ATR30、唔准遠超過地板本身、`stop_cap_atr` 存在、診斷表要有「止損太遠被拒」欄）。測試 392 → **398 項**。
- **v4.7.2（2026-11-24）**：修**掛單去向 bug**（線上 run 45407771393 見到「setup 3／成交 0／取消 0」而發現）。
  - `intraday.walk_roles()` 原本喺評估掛單時**先 `pop` 再判成交** → 掛單喺當日第一根 5m 就俾吃掉，未觸及亦消失，之後再觸及都冇份；成交率被嚴重低估、`cancelled` 漏計。改成「確認成交先 pop」，掛單全日有效（到收市未觸發才取消）。
  - 回測腳本 `backtest_futures_intraday.py` 嘅 pop 一直喺成交判斷之內 → **之前所有回測數字有效**，只有生產版 10D 受影響。
  - 新增回歸測試：`setup 數 = 成交 + 當日取消 + 無結構位 + 盈虧比拒`（去向守恒），同「有 setup 嘅角色必須嘛成交要嘛明確取消」。測試 390 → **392 項**。
  - 修正後本地 60 日實測：動量 8 setup → 2 成交／6 取消；獵人A 13 → 6／7；獵人B順 17 → 7／10；獵人B反 25 → 11／14（全部對數）。
- **v4.7（2026-11-24）**：**日內執行層重寫為四角色**（用戶定案：動量順做／獵人A順做／獵人B順做／獵人B反做參考），取消「推倉 vs 唔推倉」兩組統計。
  - `intraday.py`：新增 `ROLES`/`ROLE_SPEC`/`p5_params()`/`_levels_30m()`/`day_direction()`/`walk_roles()`/`ledger_rows()`；`P30_DEFAULTS` 加 `rr_min=2.0`、`target_ext=2.5`、`stop_floor_*`、`order_valid_sessions=1`、`allow_overnight`、`entry_look5`、`momentum_max_waves=2`、`hunter_max_waves=None`；5m 缺失 → 降級用 30m 做切入並公開標明。
  - `main.py`：`state["intraday_ledger"]` 逐日累積紙面單（保留 120 日）；狀態健康表加 `hsi_5m`。
  - `notify.py`/`render.py`：字段名改「⏱ 日內執行層（5m 切入／30m 止損／四角色）」。
  - **跨源對照（同口徑）**：角色排名喺期貨 CFD 與現貨指數之間**一致**（動量 +62/+143、獵人A +27/+39、獵人B順 +14/+17、獵人B反 +64/+28）→ 用戶定案嘅排序兩邊都成立。（第一版用唔對等口徑得出「排名反轉」，已作廢並喺八·8 留低教訓：跨源對照必須對齊切入週期＋窗口長度＋執行規格。）`backtest_futures_intraday.py` 新增 `--source spot` 先至做到同口徑對照。
  - 測試重寫 v4.2 多週期塊 → v4.7 四角色塊（21 項新斷言）。
- **v4.6（2026-11-24）**：獵人浪數上限＋反著做測試。
  - `systems.py` 新增 `hunter.max_waves`（預設 None）、CITES 登記 `H.waves`；`backtest_futures_intraday.py` 新增 `--hwaves`／`--flip none|fresh|mirror`；`backtest_futures.py` 新增 `hunter_waves`。
  - 發現：浪數規則對獵人只有日線層有效（A 款 +71→+94/筆），日內層無效；獵人 B 喺日內層係穩定反指（順 +12 vs 反 +64/筆 PF 2.54，三段全正）；鏡像反做勝率 60.9% 但每筆輸 13–16 點（R:R 塌到 0.38）→ 反做必須重推止損目標，唔好鏡像。
  - 修 `--flip mirror` 第一版冇反轉方向 → 止損喺錯側、90 單全部被拒（表現成「零單」）。
  - 測試 344 → **348 項**。
- **v4.5（2026-11-24）**：**補期貨 30m／5m 日內回測**（用戶指出上一輪只做日線）。
  - 新增 `scripts/backtest_futures_intraday.py`：5m 切入／30m 止損／2.5R 延伸目標、只掛當日單、觸發後可跨日持有、同 bar 止損優先、CFD 振幅 ×1.27 校正；量能門跑兩款（off／波動擴張代理）；支持 `--window` 模擬 Yahoo 60 日限制。
  - 發現：日內層 2.5R 延伸係主路徑（257 vs 10 單）；獵人 A 好過 B（但結論依賴數據源）；名義勝率含 36% 保本出局單；60 日窗口令獵人每筆期望跌 20%、回撤升 50%，而動量系統反而唔需要長歷史。
- **v4.4（2026-11-23）**：**用戶改用期貨數據回測**＋三條新規則。
  - 新增 `scripts/backtest_futures.py`（期貨日線主體、夜期橫盤區測試、裂口對照）；`systems.py` 新增 `wave_count()`、`hunter.target_ext`、`chan.target_ext`、`momentum.max_waves`（預設 None → 現有行為零變化），CITES 登記 `X.target_ext`／`O.waves`。
  - 修 `wave_count()` 第一版定義錯誤（日線密 pivot 下永遠得 0/1 → U2 規則靜默失效）；修夜期測試嘅循環論證（用當日收市分類再計當日開→收 → 假 97%）。
  - 測試 337 → **344 項**（新增 7 項釘住新規則與預設關閉行為）。
- **v4.3（首個可發布版本，2026-11-20）**：**用戶決定**——「vcp 和雙均線喺呢個簡報任務可以唔使了，獵人預設用 3 共振就夠，檢查冇問題就出第一個版本」。
  - **退用範圍**：`SYSTEM_NAMES = [量價系統, 動量系統, 纏論系統]`；`RETIRED_NAMES = [雙均線系統, VCP系統]`。兩套系統嘅**引擎、凍結參數、CITES 引用全部保留喺倉內**（`walk_forward` / `analyze` 只跑 `SYSTEM_NAMES`，所以佢哋唔再進入今日判斷、回測統計、附錄、圖 9、prompt、Discord 字段或模組校驗）。退用理由係實測：40 年日線下雙均線只有 26–28 筆（PF 0.59–0.66）、VCP 24–35 筆（勝率 CI 10.0–35.9%），30m/5m 層幾乎無参与 → 擺喺每日簡報只製造噪音。
  - **綜合層改名 + 門檻改 ≥2 票**：`COMPOSITE_NAME = 三系統綜合`；`votes_min` 3 → **2**（得返三套系統時 ≥3 即全票同意，40 年樣本淨得 7–8 筆、無統計力；≥2 票先至有 167–178 筆）。10A-2 逐日方向記帳仍然列 ≥1/≥2/≥3 三個口徑，邊個係落單門檻由 `P["composite"]["votes_min"]` 動態標（`_LEDGER_THRS`），唔再寫死。
  - **40 年回測（本地 Wind 日線 1986–2026，10,099 根）**：獵人 唔推倉 +7.1 點/筆（1,432 筆）、推倉 +46 點/筆（978 筆）；動量 +4 → +33；纏論 −107 → −6；**VCP 推倉反而變差**（+5,439 → −2,680，因為佢靠極少數大贏單，減半＋推保本斬断長尾）；雙均線兩組皆負。獵人共鳴 ≥4 唔推倉 +31 點/筆、回撤減近 3 倍（−14,718 → −4,976），**≥5 共鳴 40 年一單都出唔到** → 用戶選定預設 ≥3。
  - **三個靜默 bug 已修並加回归測試**（`引擎異常計數必須為 0`）：`Ctx` 預計算窗口漏 `vcp.ma_slow`（30m VCP 零單）、`dual_alignment` 硬編碼 20/60/120（groups 一改即 KeyError）、`clock_band` 年化寫死 ×250（30m/5m 失準 → 新增 `ann_bars`：30m 5,412、5m 32,472）。另修「減倉位無地板」導致嘅假贏單（地板 `max(0.6×ATR, 15 點)`）。
  - **本地回測工具鏈**（不入庫，`backtest_data/` 已 gitignore）：`scripts/load_wind_hsi.py --verify`（Wind 本地集 → 標準 bar → 跨源互證）、`scripts/fetch_backtest_data.py`（免費源增量取數 + provenance + `_check.json` 互證）、`scripts/backtest_multilevel.py`（日線→30m→5m 三級聯立，推倉 vs 唔推倉、`--gate`/`--votes`/`--no-5m-stop` 對照）、`scripts/final_report.py`、`scripts/final_variants.py`。
  - **出貨前體檢 19/19**：三系統 analyze + 多週期層（492 個交易日）+ `build_tables`（10A/10B/10C/10D）+ 注入（PROGRAM-BLOCK）+ `verify_numbers` 零異常 + HTML 8 張圖 0 問題 + Discord embed 4096 內 + 全文無殘留「五大/五系統/雙均線系統/VCP系統」字樣。
- **v4.2**：**用戶兩項要求**——①「這個可以不要：【預測】direction=低開; ~-40; …; ; ; ; ; ; key_signal=…」②「每個技術系統先睇日線級別定趨勢同位置，再從 30 分鐘圖切入；用上升/下降裂口（短期可能先補或測試裂口再延續）同最近牛熊證重貨區可能係優先攻擊方向，兩點輔助判斷當日方向；再按各自系統喺 30m 搵買賣點，配合推倉增加勝率：到 30m 短期前高/前低先減半，剩低推到買入價保本，直到目標價或當日結束了結」。
  - **①【預測】結構化行全线移除**：`prompt` 不再要求模型输出该行（并明文禁止写 `base_low=` / `gap_range=` / `key_signal=` 这类字段行），`main` 不再解析、不再追问补齐、不再落库；「開盤預測回填」附录与 Discord 的「🎯 開盤路徑」「歷史預測準確度」两个字段同时撤走；補全續寫的 prompt 也跟着改。**代码与测试是停用而非删除**：`PREDICTION_LINE=1` 可一键恢复（`state["predictions"]` 里已有的 14 条历史记录不删、只是不再新增）。模块 11 的五條路徑正文照写，只是不再机器解析。散戶反指与五系統的记录不受影响。
  - **②獵人共鳴門檻提到 ≥3**（`systems.P["hunter"]["score_min"] = 3`，用户明确要求「起碼3個共鳴先至出手」）：出手数会明显下降，这是刻意的，README 与附录红线写明「改门槛＝换一套胜率」。
  - **③新增 `briefing/intraday.py`（多週期層）**：
    - **日線層先出方向門**：每个交易日只允许用「严格 `date < 当日`」的日线（`daily_gate`）决定当天允许的 direction；日线观望 → 30m 当天不开单。
    - **同一批引擎跑 30m**：`systems.P` 里尺度相关参数按分钟级重标（`p30_params()`：20/60/120 → 8/21/55 根、SMA200 → 100 根、VCP 50/200 → 8/40、动量 look 20 日 → 16 根、缠论 min_bi_len 6 → 4、挂单有效期 3 → 4 根、日内 max_hold 8）。为此把引擎改成读 `cx.p` 而不是全局 `P`（两套尺度共用同一份规则代码）。
    - **輔助層兩條線都有自己嘅账**：`gap_records` 用**现货**开盘裂口（恒指无夜盘，跳空发生在 09:30 那一根；期指 30m 无免费源，不与夜期混算），统计「先补/测试率、补完仍延续率、收盘仍在缺口同侧率、跟裂口方向做一日嘅累积点数」，并按缺口大小（0.25–0.75 / 0.75–1.5 / ≥1.5×ATR）分档——**不凭印象说「一定会补」**；`cbbc_bias` 用**上一交易日已披露**的档位快照（恒生 T+1，天然无前瞻）取「离现货较近的一边」作为优先攻击方向，同样给命中率与累积点数。
    - **推倉 vs 唔推倉必須両組一起報**（用户选了「要，兩組都俾」）：`walk_30m(mode=…)` 两种模式**同一批入场信号、同一日最多一张单**，笔数 1:1 可比，只差出场手法；推倉＝到 30m 已确认前高/前低減半倉（无确认摆动点则用 entry±1×ATR30）→ 止損立即推到入場價 → 剩余跟原目标，未达 16:00 强制收市了結。
    - **防胜率虚高（这次最重要的一个坑）**：減半＋推保本会造出大量只赚几个点的**保本出局单**，若按「points>0 即胜」统计，胜率会从 23% 飙到 76%，但点数中位数只剩几个点。因此每条单标 `scratch`，表里同时给「保本出局 n（占比）」「剔走保本後嘅勝率」「點數中位數」，并写明猎人 v2.1 XAU 附录的独立实测：+1R 减半＋推保本把胜率 38.0%→52.0%，期望值只从 −0.071R→−0.011R（仍为负），在本已正期望的组里反而**损失** 0.176R/笔。
    - **数据层**：`sources.collect_hsi_30m()`（yfinance 主 → Yahoo v8 直取 → 腾讯 mkline 备份，三条各试一次、中间退避 4s；实测 Yahoo 30m = 828 根 / 60 个交易日；本机连续请求会被限流 429/403 → 上层降级为「本期不可用」而不用近似值补）；`sources.collect_cbbc_bands_history()` 按 `sdate` 回看恒生档位（实测可回看），**按日缓存进 `state["cbbc_bands"]`（只留最近 60 天）**，之后每天只补没缓存过的那一天。
    - **注册点全部同步**：`render.build_tables` 把 10D 拼进同一个「系統」注入键（不多开注入点）、`render_markdown/render_html` 追加 30m 附录、`notify` 多一个「⏱ 30 分鐘層（60 日样本，推倉 vs 唔推倉）」字段、`main` 的 `_HEALTH_KEYS` 多 `hsi_30m / cbbc_bands_hist / intraday` 三项（连续 3 期 missing 会告警）、`prompt._slim` 剔除 `hsi_30m.bars`（≈130KB）、`cbbc_bands_hist.by_date`、`intraday.systems.*.recent`。
    - **跨源互證（新增閘門）**：`intraday.analyze` 會將「30m 最後一根收市」與「同日日線收市」（騰訊 fqkline）对比，差超過 0.3% 就在 10D 公开写「**不一致，口径可疑**（时间戳错格/复权/盘后口径不同），本期 30m 结论只作参考」。呢个閘门係为咗防「備源换咗但口徑错一格，缺口与前高前低全部错位而统计表照样输出」呢类静默错误。
    - **備源新增 easy-tdx（可選、非硬依賴）**：`sources.tdx_hsi_30m()` 走通達信 `HK_INDEX/HSI`，实测 700 根 30m 舆腾讯日 K **63 日收市价零差异**；两个口径坑已处理（TDX 时间戳＝bar 结束时间 → 减 30 分钟对齐 Yahoo；TDX 指数量能单位不同 → 只取 OHLC）。详见「八·3」逐条核对表（包含对「pip install easy-tdx」「原生缠论多级别联立」「stock-sdk 支持港股分钟」三条宣称嘅纠正）。
    - **测试 294 → 336 项**（offline 320 + sources 16）。除 v4.1 既有断言外，新增：30m 层离线可跑、30m 参数与日线分离、两模式笔数 1:1、每日每系统最多一单且不跨日、出场时间不早于入场、减半＋保本的点算术与 `scratch` 标记、未减半打止损不算保本、裂口统计与分档、重货区快照 `as_of` 必须早于当日（无前视）、10D 写明 60 日样本与两组对照、附录带 digest、Discord 字段与 4096、prompt 输入不含 30m 逐根序列、30m 缺失明确降级不用日线冒充、**跨源互证两条**（一致 / 不一致要公开标「口径可疑」）、**easy-tdx fixture 六条**（700 根真实样本、bar 结束→开始时间转换、每日 10–11 根、63 日与腾讯日 K 互证零差异、未装不炸、指数在 `HK_INDEX` 而非主板市场）。
  - **仍未做/边界**：30m 层**不做实盘纸面单回填**（只回测 60 日）；实盘追踪仍只有日線層嗰 6 條 `state["sys_signals"]`。原因是分钟级实盘要逐日抓 30m 且 Yahoo 有速率限制，先把计划与统计做对，再决定要不要加日内台账。

## 十二、網頁版深色終端風 ＋ 推送 GitHub Pages（v4.9，2026-12-09）

用戶要求：「把港版盤前簡報做成像美股版（us-sector-rotation-site／港股板塊輪動簡報嗰套深色終端風）
的格式風格，並發送到另一個開了 GitHub Pages 的倉庫（網域 hkbrief.geminix.ccwu.cc）」。

### 改咗乜

- **`briefing/render.py`**：`briefing.html` 由淺色主題改**深色終端風**，與美股板塊輪動簡報同一套
  視覺語彙：終端深底 `#0D1117`、卡片 `#161B22`、琥珀強調 `#E3B341`；頁眉「每日港股盤前簡報」＋
  豎排印章「晨報」＋時窗徽章＋琥珀起筆分隔線；正文模組用琥珀竖線標題；表格數字右對齊、
  **漲＝琥珀／跌＝淺灰**（只給「整格就係帶符號數字」嘅单元格上色，備注/代碼/日期唔誤傷）；
  表格包 `.tbl-wrap` 窄屏横向滾動。**內容链路完全唔變**：採集、LLM 解讀、程式注入表、校驗、
  Discord、回填照舊，只改外觀層。
- **圖表深色轉換 `_dark_chart()`**（只喺網頁路徑 `_echarts_init` 生效）：只改「底／文字／軸／
  網格線／tooltip」嘅顏色——現貨線黑→亮、markLine 标签白底→深底、陰陽燭換美股版口徑
  （陽＝空心亮邊、陰＝淺灰實心）、dataZoom 滑块琥珀化；**系列語義色保留**（牛藍 `#2563EB`／
  熊紅 `#DC2626`／南向綠／琥珀——正文同圖例都引用咗佢哋，唔可以換）。Discord PNG
  （`write_overlay_spec`）行淺色路徑，**唔受影響**。
- **倉根 `CNAME`（v4.9 加、v5.4 取消）**：v5.4（2026-12-09 用戶要求「暫時不用連接網域」）已刪倉根
  `CNAME` 檔、workflow 不再複製佢進 `site/`；網站一律行 `https://<owner>.github.io/<pages-repo>/`。
  日後想绑自訂域名先恢复 CNAME 機制（倉根放返 CNAME 檔＋workflow 加返複製一步）。
- **`.github/workflows/daily-briefing.yml` 加三步**：
  1. `Prepare Pages site`：`site/index.html`＝最新報告、`site/briefing/latest.html`＝固定鏈接、
     `site/briefing/<date>/`＝當日存檔（html/md/data.json/health.json）；
     日期口徑與 main.py 對齊（補跑日期優先，否則北京今天）。
  2. `Push site to Pages repo`：**append-only**——先 clone Pages 倉再 commit（保留歷史日期存檔），
     空倉先退化 init＋force-push；`continue-on-error`：網站推送失敗**唔拖埋** artifact／output commit／
     Discord（簡報本体優先）；未設 vars/secrets 只跳過推送並喺 Step summary 提示。
  3. `Post Pages link to Discord`：推送成功先發純文字訪問鏈接（Discord 唔 linkify embed title）。
- **`tests/test_render.py`** 加 18 項離線斷言（`_dark_chart` 顏色映射／語義色保留／陰陽燭口徑／
  表格數字上色／`render_html` 冒煙）。
- **新腳本**：`scripts/probe_reachability.py`（數據源可達性探測，見下）、`scripts/rerender_html.py`
  （用快照＋既有 briefing.md 正文**離線重渲染**新模板 HTML，俾往期簡報改版用，唔燒 LLM）。

### 四檔主題（v5.9，2026-12-15）

網頁版由「只有深色」擴成四檔，`dark`（原樣）｜`gold` 暗金｜`neon` 霓虹｜`light` 白日，
三處改動，全部落在 `briefing/render.py`，內容鏈路與 Discord PNG 完全不受影響：

1. **`DARK_CSS` 尾部追加主題覆寫**：`html[data-theme="gold|neon|light"]` 只覆寫 CSS 變數
   （`--bg --card --card-2 --line --txt --accent --up --down --candle-up …`），`dark` 唔動，
   只補幾個原本缺的語義變數（`--accent-weak/--blue/--purple/--sel-bg/--warn-bg/--err-bg`）。
2. **`THEME_JS` 常數＋`</style>` 之後插 `{THEME_JS}`**（注意：一定要在 `</style>` 之外，
   放進 CSS 裡會被當樣式吃掉、主題唔生效）：
   - 解析次序 `?theme=` → `localStorage['sr-theme']` → `dark`；hub 開 iframe 時帶 query，第一幀就係對嘅色；
   - 攔 `echarts.init/setOption`，用 `PAL`（hex 表）＋`RGBA`（半透明表）把深色字面值換成當前主題色，
     切主題時 `setOption(opt,{notMerge:true})` 重繪（7 張圖全部登記在 `__srCharts`）；
   - `RGBA` 表專門處理 hex 表映射唔到嘅 `rgba()`：未補裂口帶 `rgba(255,255,255,0.22)`、dataZoom
     滑條底 `rgba(22,27,34,0.6)`、區間陰影 `rgba(48,54,61,0.35)`、filler `rgba(227,179,65,0.12)`；
   - `neon` 陰陽燭強制陽綠 `#0FA958`／陰紅 `#F0355A`（`CAND`＋`fixC`），其他三檔沿用各自口徑
     （白日陽燭橘黃 `#F2A93B`／陰燭黑、暗金琥珀／灰藍）；
   - 右上角 `<select id="theme-sel">`（label 包 `.sr-theme-pick`，箭頭用 CSS 三角形，唔用 `▾` 字符）；
   - `postMessage({type:'sr-theme',theme})` 只放行 hub 白名單域／同源／`file:`；同域時 `storage` 亦會跟隨。
3. **回滾**：原檔已備份在 `_srtheme_backup/render.py.orig`；`python scripts/rerender_html.py --date <date>
   --out <dir>` 可把任何一期用新模板離線重出，唔需要重採集。

驗證：`output/2026-12-14` 樣本四檔逐一截圖（黑夜／暗金／霓虹／白日），霓虹陽綠陰紅、
白日陽燭橘黃陰燭黑、暗金缺口帶轉琥珀，`dataZoom` 滑條亦跟主題，`dark` 與改動前逐像素一致。


### Pages 倉設置（一次性）

1. 新建一個**空嘅 public 倉**（名自定，例如 `hk-brief-site`），唔好放內容（workflow 會推成個 tree 過去）。
2. 該倉 Settings → Pages → Source＝「Deploy from a branch」→ Branch＝`main` / `(root)`。
3. DNS 自訂域名：**暫停**（v5.4 取消，用戶暫時不用連接網域）。日後想绑先加 CNAME 記錄
   `hkbrief` → `<owner>.github.io`，並恢复倉根 CNAME 檔＋workflow 複製步。
4. **源倉**（本倉）Settings → Secrets and variables → Actions：
   - `vars.PAGES_REPO` ＝ `owner/hk-brief-site`（owner/repo 格式）
   - `secrets.PAGES_DEPLOY_PAT` ＝ 對該 Pages 倉有 push 權限嘅 PAT（classic 需 `repo` scope；
     fine-grained 就該倉 Contents: Read and write）
   - 未設置時 workflow 只跳過推送（HTML 照存 artifact 同 output/ commit），簡報本体不受影響。
5. 手動 Run workflow 或外部定時器觸發後網站自動更新；`https://<owner>.github.io/<pages-repo>/`＝最新報告。

### 本地預覽（唔經網絡、不調 LLM）

```bash
python main.py --from-data output/2026-12-08/data.json --no-llm --no-discord   # 快照重渲染（正文係佔位）
python scripts/rerender_html.py --date 2026-12-08 --out /tmp/dark             # 快照＋既有 md 正文重渲染
```

### 數據源可達性實測（2026-12-09；用戶要求：原源保留唔換，只加備源）

| 源 | 本機（內地板） | GitHub Runner | 備註 |
| --- | --- | --- | --- |
| 新浪 rt_hk／gb_／hf_／int_nikkei | ✅ | ✅ | 美股／期貨主源；亞太第三備 |
| 騰訊 qt 報價 | ✅ | ✅ | |
| 騰訊 fqkline 日 K（web.ifzq 同 ifzq） | ✅ 両域名 | ✅ | 恒指／恒生科技日 K 主源；**v4.9 加同口徑域名備份** |
| 騰訊 mkline 分鐘 K（web3.ifzq） | ❌ DNS | 可能 | 只當備源（照舊） |
| 東財 push2／push2his | ❌ WAF | ❌ WAF（502 實測） | 両環境都被擋 → 照舊降級 yfinance／新浪 |
| 東財 datacenter（南向資金／持股） | ✅ | ✅ | 南向資金主源 |
| HKEX（南向持股／衍生品／CCASS） | ✅（約 8s，慢） | ✅ | 南向持股主源 |
| stockanalysis.com | ✅ | ✅ | 盤後互證 |
| Yahoo／yfinance | ❌ 403 | ✅ | 盤後兜底／利率／VIX／DXY；本機被擋屬正常，**唔因呢個換源** |
| FRED | ❌ timeout | 不穩（timeout 實測） | 照舊降級 yfinance ^TNX 等 |

結論：**冇換任何現有源**；只為 `tencent_kline` 加咗一個同口徑域名備份（fqkline 两个域名互補），
其餘維持原本多層降級鏈。探測腳本：`python scripts/probe_reachability.py`。

## 十三、v5.0（2026-12-09 用戶十二項要求）：圖表重組＋模塊精簡＋歷史數據庫

### 圖表重組
- **移除**：恒指/恒生科技趨勢圖、ADR 折溢價圖、舊南向條形圖、開盤跳空路徑圖。
- **疊加圖**（恒指日 K × 牛熊街貨檔位）：陰陽燭改**陽橘黃／陰灰**；**未補嘅裂口跳空**用豎虛線標出
  （上裂口橘黃、下裂口灰，标签「未補裂口↑/↓」）；脚註只留一句「最近牛熊重貨區離現貨幾多點」。
- **牛熊街貨趨勢**：六日 → **30 日**（數據＝state 逐日檔位缓存 `cbbc_bands_hist`，相對期指張數口徑）。
- **四幅新合成圖**（主圖一律恒指陰陽燭，陽橘黃/陰灰；副圖掛在下方共享 x 軸＋slider）：
  1. 南向資金一年：副圖＝逐日淨流量柱（流入橘黃/流出灰）＋**20 日淨流量均線**；
  2. 牛熊證一年：副圖＝牛/熊街貨柱（牛藍/熊紅，**份數口徑**）＋**牛熊比 20 日均線**（右軸）；
  3. 期權一年：副圖＝**put/call IV skew** 日頻線；
  4. CCASS：五隻權重股淨變動橫向柱（增持橘黃/減持灰，萬股）。
- **PCR 口徑警告**：HKEX 免費檔（RP006）**冇 per-strike 未平仓量／成交** → 冇真 put/call ratio；
  副圖用 skew（put IV − call IV）做日頻代理，圖腳已標明，正文唔准講成 PCR。

### 模塊精簡（prompt 重寫為 9 模組）
- 取消 **ADR 盤前折價**、**權重板塊速覽**；`MODULE_TITLE_KEYS` 同步改 9 個。
- 九個模組（隔夜美股盤後／宏觀／夜期期指／南向資金／今日焦點／CCASS／牛熊證街貨／期權／開盤預測）：**只簡易總結、唔羅列**（散戶反指係附錄、唔係模組）；
  數據表注入停用（`_INJECT_KEYS` 清空；`inject_tables` 加 `key_map` 參數保留機制，空鍵＝不注入不進附錄）。
- 散戶反指附錄只留統計總結（逐日記錄表移除，記錄仍存 `state["retail_signals"]`）。

### 歷史數據庫（用戶提供＋runtime 補新）
- `data/history/southbound_flow.csv`：南向日頻淨買入 2014-11-17 起（東財 RPT_MUTUAL_DEAL_HISTORY，
  同 runtime 同源同口徑）；`data/history/cbbc_ratio_2026.csv`：恒指牛熊街貨 2026-01-02 起
  （HKEX 月度包「份數」口徑，231 個交易日）。生成腳本：`scripts/generate_southbound_history.py`／
  `scripts/generate_cbbc_ratio_history.py`（月度重跑即可延長基線）。
- **runtime 只補新日**：南向 `collect_southbound` pageSize=300（含最新日，同口徑直接接落基線後面）；
  牛熊份數口徑 runtime 補唔到（恒生免費頁係相對期指張數）→ 一年圖覆蓋到基線尾日，圖腳標明。
- `collect_all` 新增 `history_base`（southbound/cbbc/iv_skew 三份基線）入 data.json；
  `briefing/history.py` 加載（**utf-8-sig**：CSV 帶 BOM，直讀 utf-8 首列键名會中 BOM）。
- IV skew 歷史＝`options_data/hkex/iv_daily.csv`（runtime 逐日累積，覆蓋自 2026-11-18）。

### 驗證
- 離線測試全綠（`python tests/run_all.py`）；SSR 圖表驗證 8 圖 0 問題（`scripts/check_charts.cjs`）。
- 已知邊界：離線預覽嘅正文仍係舊快照嘅模型文字（11 模組舊版）；**9 模組精簡版由下一次 LLM run 生效**。

## 十四、v5.1（2026-12-09 第二輪）：期權數據入庫＋底部/頂部警示＋裂口白带

### 期權數據（用户库新增）
- `data/history/hsioption_daily.csv`：恒指期权**日度汇总**（2025-10-02→2026-12-08，292 个交易日）——
  PCR_成交量／PCR_持仓量／成交量加权引申波幅／合约序列数／成交金额。来源＝HKEX「恒生指数期权每日
  市场报告」彙編（抓取脚本 `scripts/fetch_hsioption_daily.py`，用户库同名）。
- 期权合成图副图改**持仓PCR（琥珀）＋成交量加權IV（灰，右轴）**——真 put/call 比，取代 v5.0 嘅
  IV skew 代理。**成交量PCR 属 D 级噪音**（`研究结论_可靠性评级.md`）→ 不画；skew 改行警示标记。
- 全链明细（65MB）不入 repo；需要 skew 基线时跑用户库嘅回测脚本再抄面板（见下）。

### 底部/頂部警示（用户回测结果做成指标）
- `data/history/hsiopt_panel.csv`：用户多因子回测面板（2026-01-02→2026-12-08），含日频 skew／z 值／
  牛证街货占比／持仓PCR／南向20日累计——**警示规则直接用面板 z 值，唔自己重算**（面板冇 score 栏；v5.6 复核已由 `_PANEL_COLS` 移除幽灵字段）：
  - 底部＝**`skew>2`（绝对阈值）**——用户 2026-12-09 指定「大于2比较少噪音」：回测分档 skew 2–3
    未来20日 +2.15%／胜率 67%（n=24）、>3 +4.56%／83%（n=6）；滚动 z 版（z>1 且牛证z<0，84%）
    在 2026H2「skew 持续盘高 1.5–2.5」时误触（H2 条件收益 -1.79%），故改绝对阈值；
  - 顶部＝`(z_bull_share>0.5 且 z_pcr_oi>0.5) 或 sb_20<-300`（未来 20 日胜率 0%；B 级防守滤网）。
- **v5.2（2026-12-09 用户要求）：pins 搬去期权合成图**（警示与 PCR/IV 情绪源同图，读得埋一起）；
  底部＝琥珀 pin 钉在当日低位、顶部＝灰 pin 钉在当日高位；期权图脚注写触发次数与口径；
  叠加图脚注收回单句（最近重货区离现货多少点）。
- **可靠性评级照抄用户结论**：B+/B 级、係「位置警示」唔係方向预测；skew 有用的是「恐慌的边际跳升」
  而非持续高水位（2026H2 失效案例已记录）。
- **runtime 降级**：面板尾之后的新日，skew 由 iv_daily（RP006）接龙 → 底部规则（skew>2 绝对阈值，
  唔需要 z）**可以延长**；牛证份数／期权PCR 补唔到 → 嗰组顶部规则不触发（宁漏报唔冒充），
  顶部只剩南向 20 日规则（套喺 briefing_date 嗰日）。月度延长＝重跑用户库回测脚本后
  把新面板抄入 `data/history/hsiopt_panel.csv`。

### 裂口显示改横向白带
- v5.0 嘅竖虚线标记改为**横向白色带**（markArea：带宽＝裂口区间、由裂口当日至最新一日、
  `rgba(255,255,255,0.22)`、标签「未補裂口」）——用户指定。

### 验证
- 离线测试全绿（含 v5.1 新增：期权/面板加载、警示结构、rolling_z、裂口白带、警示 pins）；
  SSR 8 图 0 问题。

### v5.3（2026-12-09 第三轮）：LLM 双通道＋AI 罢工降级
- **通道顺序（用户指定）**：`GROQ_API_KEY`（主，`https://api.groq.com/openai/v1` ＋
  `qwen/qwen3.8-27b`）→ `NVIDIA_API_KEY`（备，nemotron-3-ultra-550b-a55b）。冇 key 嘅通道
  跳过；每通道内部 3 次指数退避重试；通道死透先换下一通道（`briefing/llm.py::_providers`）。
  Groq 唔传 NVIDIA 嘅 `chat_template_kwargs.enable_thinking`（qwen 系列唔食）。
- **模型死掉照出报告（用户指定）**：所有通道失败 → `LLMUnavailableError` → main.py 接住改行
  `llm.strike_content()` placeholder 正文——**全部模组标题齐**（程式表照常注入）、每模组一行
  「AI 罷工」提示；run 照 exit 0、Discord 照推、快照照落盘。图表/表/数字全部程式生成，
  唔受模型影响。HTML 徽章同 md 尾注改行 `render._llm_label()`：显示实际通道（groq · model／
  nvidia · model）或「AI 罷工（模型不可用，圖表/數據表不受影響）」；`--no-llm` 显示「程式運行」。
- 部分失败仍不阻断发稿嘅旧行为保留（截断补全/追问/溯源只记 log 或标 banner）。

### v5.5（2026-12-09 第四輪）：Discord 精簡格式＋Groq 通道接返 workflow
- **Discord 訊息精簡（用戶指定）**：只發**牛熊證疊加圖**附件＋`md:`／`html:` 兩條連接；
  **唔發** html 檔案、**唔發** embed／其他文字內容。`notify.send_discord()` 改行新簽名
  `(webhook, date, png_fp, md_url, html_url)`；舊 embed 邏輯保留喺 `_build_embed`（測試仍用）。
- **連接邊度嚟**：`main._site_links()` —— 優先 Pages 站（`PAGES_REPO` env →
  `https://<owner>.github.io/<repo>/briefing/latest.md`／`latest.html`；Prepare 步驟而家會連
  `latest.md` 一齊推）；冇 Pages 就退 GitHub raw `output/<date>/briefing.*`（commit 步驟後 accessible）。
  已知時序限制：訊息喺 Pages push／commit 步**之前**發出，第一 click 可能扑空或見舊版，推送完成後連接先生效。
- **workflow 移除「Post Pages link to Discord」步**：main.py 訊息已帶連接，避免一次 run 發兩條 Discord。
- **Groq 通道接返 workflow**：run 130400028160 日誌實測 `LLM OK [nvidia/...]`——**groq 根本冇被嘗試**，
  因為 job env 漏接 `GROQ_API_KEY`（v5.3 只改咗 config/llm，workflow 冇傳）。而家 job env 加返
  `GROQ_API_KEY: ${{ secrets.GROQ_API_KEY }}`＋`PAGES_REPO: ${{ vars.PAGES_REPO }}`。
  **用户須喺 GitHub Secrets 設 `GROQ_API_KEY`**，否則仍行 nvidia 備通道。

### v5.7（2026-12-09 第五輪）：NVIDIA 主、Groq 備＋精簡 prompt 降級
- run 130455500721 實測：groq 免費層 **ITPM=7000** 拒全量 prompt（~127k tokens、HTTP 413）→
  用戶拍板：**groq 改做備用通道、nvidia 行主；俾 groq 嗰陣用精簡 prompt**。
- `llm._providers()` 順序 **NVIDIA→groq**；groq 通道帶 `max_chars` 上限（`GROQ_MAX_PROMPT_CHARS`，
  預設 7000、1 字符≈1 token 保守口徑）：prompt 超限時 `llm.generate_briefing` 自動改用
  `prompt.build_slim_user_prompt()`（curated digest、<7000 chars）；連 slim 都超限或冇 slim 就跳過
  該通道；全死先 AI 罷工降級（報告照出）。
- slim digest 只留各模組簡易總結嘅關鍵數字；**全量表格仍由程式注入**，唔受精簡影響；
  digest 冇嘅數字以程式表為準、模型唔准編造。
- 升級 Groq tier 後調高 `GROQ_MAX_PROMPT_CHARS` 即可俾 groq 食返全量 prompt（代碼唔使改）。

### v5.8（2026-12-10 第六輪）：用戶八項改良
1. **未補裂口可勾選**：裂口白带搬去獨立系列（`series[1]`＝「未補裂口」空 data＋markArea）；
   圖上方 checkbox「顯示未補裂口」用 `replaceMerge:['series']` 開關；PNG 附件不受影響。
2. **牛熊×恒指圖副圖改牛熊比棒型**：副圖＝牛÷熊比棒型（琥珀）＋**分界線＝1** 虛線；
   舊牛/熊街貨柱＋20日均線移除（份數口徑見 data/history 同 cbbc_ratio CSV；v5.12 起 cbbc30 圖亦取消）。
3. **模組 gate by signal**（`data["gates"]`，main.py 計算）：CCASS 最大 |Δ%| ≥ `CCASS_SIG_PCT`
   （預設 0.5）先出正文段／全表，否則一行「無顯著變動」；夜期 |基差−前日基差| ≥
   `NIGHT_BASIS_SIG_PTS`（預設 20 點，前日基差存 `state["basis_hist"]`）否則併入模組 9；
   retail 附錄只在 signal firing 先注入。prompt 同步規則＋digest 帶 gates。
4. **正文去重**：`render._dedup_restatements()` 刪「數字全見於程式表＋句長≤50＋無結論關鍵詞」
   的復述句；prompt 加「唔准復述表/圖數字」規則。
5. **Discord headline**：content 加一行「方向（偏高開/偏低開/不明）＋恒指昨收＋夜期%＋implied gap＋南向」。
6. **失敗分層**：log 分 `info：`（主通道失敗退備成功）vs `warning：`（AI 罷工）；頁眉徽章同步
   （綠 info／紅 warning）；`LLMResult.failover` 記錄成功前失敗嘅通道。
7. **基線現況**：options 日度同步到 2026-12-09（293 日）、南向同步到 2026-12-09（2769 日）；
   **三年基線攞唔到**——HKEX dayrpt 存檔深度只到 ~2025-10（實測 251002 OK／250102 404），
   cbbc 月度包只到 2026-12-08；IV 分位/skew z 窗口受源限制，如要更長基線需付費源或用戶補數。
8. **採集時間改 HKT**：頁眉/md 頭顯示 `YYYY-MM-DD HH:MM HKT`（UTC+8）；data 欄位保留 UTC 原值。

### v5.9（2026-12-10 第七輪）：CCASS 席位分析（用戶研究接入）
- **新模組 `briefing/ccass.py`**：席位分類（北水 A00003/A00004、散戶券商、外資託管、投行(對沖)、
  中資券商、本地銀行、混合最大戶）＋`analyze()` 產出**異常席位變動**（|Δ佔總持股| ≥ `CCASS_ANOM_PCT`
  預設 0.05%，或首次進入 top-10；**投行對沖席位預設排除**——佢哋嘅倉好多係牛熊證/窩輪對沖，
  唔係方向性看法）＋**散戶 vs 機構背離度**（散戶券商合計流向−託管銀行合計流向，top-seat 口徑、T+1）。
- **席位歷史累積**：`data/history/ccass_seats.csv` 逐日落 top-10 席位（6 股 ×~10 席 ≈60 行/日）；
  `ccass.build_streak()` 由佢計「新入場」「連續 N 日吸籌/減倉」注記。
- **universe**：`CCASS_WATCH` 改 env 可扩（逗號分隔），預設加 **07300（一倍做空恒指）**；
  源頁返回 200+ 席位但快照只存 top-10 → 背離度係 top-seat 口徑，脚註寫明。
- **模組 6 渲染**：gate 顯著時喺差分表後加異常表＋背離度行＋類別合計行；唔顯著時照舊一行「無顯著變動」。
- **prompt 規則**：引用席位變動要帶類別標籤＋投行對沖 caveat；背離解讀規則寫入模組 6 指引。
- 坑（用戶實測筆記，已寫入 ccass.py docstring）：CCASS 係託管通道唔係資金身份；T+2 交收；
  只有最近 12 個月存檔（更長歷史靠自建累積）；只能按日期+股票查、唔可按券商反查。

### v5.12（2026-12-10 第八輪）：圖表整併
- **取消牛熊證街貨 30 日趨勢圖**（用戶：可以取消）；街貨口徑仍喺 data/history／cbbc_ratio CSV。
- **CCASS 席位分析改做兩張圖**：`chart_ccass_anom`（異常席位 Δ佔總持股%，加＝琥珀／減＝灰，
  x 軸帶代碼·席位 ID·類別）同 `chart_ccass_div`（席位類別合計Δ萬股，subtext 報「背離＝散戶−託管」）；
  冇差分／源暫缺時行空狀態＋原因 note。v5.11 嘅文字面板移除。

### v5.17（2026-12-10 第九輪）：對沖平倉 vs 真實減持——數據層接入
- **源 #1 北水序列**：CCASS 解析時抽 `A00003`／`A00004`（中國結算＝滬/深港通通道）→
  `data["ccass"][code]["northbound"]` ＋ `data/history/ccass_northbound.csv` 日頻落盤。
  港股唯一「每日、精確、無估算誤差」的外來資金流向（A 股北向 2024-08 停更，港股通暢）。
- **源 #3 部分（dqe 逐股期权汇总）**：`collect_dqe_opt_oi()` 抓
  `hkex.com.hk/eng/stat/dmstat/dayrpt/dqe{YYMMDD}.htm`（實測 11.5MB、純文字排版），
  regex 切 fixed-width 欄位：HKATS code／name／(5位代碼)／volume T・C・P／**OI T・C・P**／IV% →
  `data["dqe_opt_oi"]` ＋ `data/history/dqe_opt_oi.csv`。OI 跳升＝對沖倉位直接證據。
  逐股 section（期权 chain）同 **HSI/HSIS 期货 OI**、**沽空數據** 唔喺 dqe 入面 → 待用戶俾
  期貨 OI 檔案名同沽空源 URL 先接（dqe 全頁冇 "short" 字樣、dayrpt index 404）。
- **綜合判定設計（待源齊後implement）**：每股每日 ΔCCASS 類別分解（北水/散戶/託管/投行）
  ＋ 北水 Δ ＋ 期权 OI Δ ＋ 沽空比率 Δ → 規則：CCASS 減＋沽空升/OI 跳＝對沖平倉；
  CCASS 減＋沽空平＝真實減持；出圖＝每股信號表＋ΔCCASS 類別堆疊棒＋OI/沽空 Δ 線。

### v5.18（2026-12-10 第十輪）：三源合流——對沖平倉 vs 真實減持（用戶數據源手冊接入）
- **沽空解析** `collect_short_selling()`：`smstat/dayquot/d{YYMMDD}e.htm`（實測 20.9MB、無反爬）。
  手冊三坑全跟：`&nbsp;` 還原單空格再切固定欄位；段名出現兩次 → `rfind` 取正文；**當日表＋前日調整表兩個都抓**
  （初報 vs 終值）。沽空比率＝沽空金額/總成交金額；全市場佔比一併算。落 `data/history/short_selling.csv`。
- **期貨期權日報** `collect_futures_oi_daily()`：手冊更正——`dqe` 係 SUMMARY、期權期貨係**獨立檔**
  `hsif/hhif/mhif/hsio{YYMMDD}.htm`（4-5KB/374KB）。三段 pipe 排版取第三段尾 OI/ChangeInOI 逐合約加總 →
  `futures_oi_daily.csv`＋`data["futures_oi_daily"]`。v5.17 嘅 dqe 解析器（逐股期权汇总）仍然有效、職責唔變。
- **判定引擎 `briefing/flow.py`**（手冊 §4/§5 矩陣）：每股 watch 股輸出判定＋可交易性——
  投行Δ↓＋沽空↑/OI↑＝對沖平倉；↓＋平＝真實減持；↑＋平＝真實外資建倉；託管↓＋南向↑＝外資賣北水接；
  託管↑＋南向↓＝外資接北水撤；零售↑＋平＝散戶接貨機構派（反向）；市場級第 8 行（HSI 期貨 OI↑＋價跌＋全市場沽空↑）＝新空進場。
  **targeted gating**：缺源只封依賴嗰條規則（如沽空/OI 缺 → 判定標「對沖未驗證」），唔一刀切「數據不足」。
  判定表渲染入附錄（`flow_appendix`）。
- **待辦**：判定圖（ΔCCASS 類別堆疊棒＋沽空/OI Δ 線）留下一輪——z-score 要 20 日沽空歷史累積先有意義；
  個股期權日報檔名手冊確認冇（fut/opt/stkopt 全 404）→ 個股 OI 用 dqe 汇总頂住。

### v5.20（2026-12-11 第一輪）：沽空解析器升生产版＋42 日歷史 seed＋相對倍數
- **解析器移植用戶 s9 生产版**：行首可選 `[%*]` 標記欄（漏掉少抓一成）、dedup by code
  （桌面＋手機兩套行）、latin-1 解碼＋entity 還原＋全頁剥 tags、段邊界＝正文後第一個 KW_B。
- **覆蓋率校驗**：`Sec. Traded` / `Today's Turnover` 反向核對（用戶實測帶 91.7~92.3%）；
  超出 80~97% 帶就 warning「解析器可能漏行」。
- **42 日沽空歷史 seed**：`scripts/seed_short_history.py` 由用戶 `CCASS/flow/short_parts` 存檔
  一次寫入 `short_selling.csv`（35,995 行）＋`market_short.csv`（42 日）→ z-score／相對倍數
  由第一天就有基線（00700 最後 12.8%、市場 24.479% 同用戶引用數字吻合）。Seed 係一次性动作、覆蓋寫。
- **flow 相對倍數**：個股沽空比率 ÷ 當日全市場比率（手冊校正：才係可比強弱指標）vs 自身 20 日帶；
  歷史唔夠退個股自身 z。市場級 signal8 改用 **20 日中位帶**（中位 ~20.06%）取代固定 15% 閾值。
- **方法論注記**（用戶實測報告 §1）：散戶 vs 機構係**同期描述**——相關強但無領先力，
  唔當獨立預測信號；附錄明文標注。
- **用戶 flow folder 評估**：值得**吸收**（解析器／archive seed／相對倍數／fig1-3 圖表設計），
  唔值得并行跑（重複抓取＋維護）；判定圖（fig1 席位異動堆疊棒／fig2 背離／fig3 沽空交叉）
  下一輪移植入 render，用我哋嘅 seat/short history。

### v5.21–v5.25（2026-12-11 第七、八輪）：籌碼流圖表＋qwen4 複核修正
- **v5.21**：00700 一年席位＋股價 seed（`seed_ccass700_history.py`）；背離圖 `chart_flow_div`
  （用戶 fig2 復刻：累計 bp 三線＝機構藍/散戶紅/南向橘虛＋股價灰右軸）。
- **v5.22**：恒指×期指OI×牛證佔比圖 `chart_hsi_oi`（fig7 復刻）；四象限/假買盤/殺倉/週內信号
  （flow.py）；cbbc loader 加活躍證數目（bull_active/bear_active）。
- **v5.23**：多股 seed（`seed_multi_seat.py`，11 股）；背離圖逐股篩選 dropdown；
  OI parts 補到 12-10（`seed_hsi_oi --parts`）。
- **v5.24**：workflow indent 修——run block scalar 入面嘅 6-space 行切斷 block → YAML parse fail
  → GitHub 顯示 path 而非 name、Run button 消失。
- **v5.25（qwen4 複核修正）**：M1 背離圖初始 option 取第一個有 option 嘅股（KeyError 防炸 HTML）；
  M2 六個 `append_*` 加 header 過濾（header 行唔再混入數據體）；M3 top-30 口徑統一
  （主路徑/backfill/seed）＋佔比欄統一 pct_issued；M4 `seed_multi_seat` 讀 `part*.csv`
  （00700 唔再被跳過→246 日）；m5 template `#` 註解改 HTML comment（之前漏出頁面）；
  m6「20日中位」改真中位數；m7 四象限零值不入格；m8 相對倍數基線剔走當日；
  m9 沽空缺時真實減持降級未驗證；m10 新入席席位喺 analyze 層用 cur/prev 直接判定
  （差分表只輸出新舊都在嘅席位，舊分支係死代码）；m11 flow 分組由 ccass.SEAT_CLASS 推導
  （分類單一來源）；m12 `seed_ccass700` 改 merge＋top-30；n15 expose 喺 init 成功嗰陣先做；
  n16 附錄 bool 改係/唔係；n18 history 喺 loop 外 load 一次。
- **移除**：`chart_ccass_anom`／`chart_ccass_div` 兩張圖（用戶 2026-12-11 要求移除；
  散戶 vs 機構觀測由背離圖承擔）。

### v5.26（2026-12-11 第九輪）：牛熊證街貨分析表＋日內吸收行＋Discord 帶分析
- **新模組 `briefing/cbbc.py`**：牛熊證街貨結構表（用戶截圖格式）——牛證（下方）/熊證（上方）×
  最近收回價／距離／該檔張數／1% 內／1.5% 內／全遊張數；bullet＝掃蕩成本（跌/升 1.5% 掃幾多張、
  邊側「料」厚，proxy 口徑標明）＋讀法（最近檔密度 vs 深檔有量嗰檔）。
- **日內吸收行**（用戶日內吸收檢驗報告）：收盤位置 (close−low)/(high−low)；殺倉日加解讀
  （殺牛日收盤位置預期較高／殺熊日較低，雙匹配 p=0.006/0.015）＋**只值當天、唔延續隔夜** caveat；
  冇殺倉事件就標「吸收檢驗只喺殺倉日有意義」。
- **插入位置**：模組 7（牛熊證街貨分布分析）標題之下；`render_html` 加 idempotent 插入
  （rerender 用舊 md 時都生效，full run 的 md 已帶就跳過）。
- **Discord**：`send_discord` 加 `extra_text` 參數——牛熊分析純文字版一齊發（放最後，
  超長截斷只削分析、唔削連接）。
- 數據鍵核對：`cbbc_street.bull/bear`＝[收回價, 張數]（唔係 cbbc.bulls）。

### v5.27（2026-12-11 第十輪）：移除三軸底圖、結論入期貨/夜期正文
- **移除 `chart_hsi_oi`**（恒指×期指OI×牛證街貨佔比三軸圖）——用戶：「太亂、不好看、不用顯示」。
  `_hsi_oi_option` 函數同 box/init 一併移除；template 留 HTML comment 記原因。
- **新 `flow.futures_notes_md(data)`**：「期貨/夜期影響（可能性最高嘅結論）」文字塊——
  四象限＋quad_note、假買盤（散戶偏多×OI 5日）、殺倉事件（T+1 caveat）、週內信号、
  恒指期貨總 OI＋日變化、全市場沽空比率 vs 20日中位帶。guard：完全冇信号回空字串。
- **插入模組 3**（夜期與期指）標題之下：`_insert_after_module3`；render_markdown 同
  render_html 都做 idempotent 插入（marker「期貨/夜期影響」），rerender 舊 md 都生效。
- 測試：container 斷言改（chart_hsi_oi 不在場）＋futures_notes_md 三條斷言。

### v5.30（2026-12-14 第十一輪）：牛熊口徑修正＋精確收回價梯級＋累計掃蕩表入 Discord

**背景**：用戶核對 12-14 簡報第 6 模組，發現「升 1.5% 掃 410 張熊證（13.1%）→ 上方料厚得多」
同「下行殺牛風險較大」讀落矛盾，追查後係三層口徑問題（同豆包管道對賬後確認）。

- **修 bug①分母**：`_side_stats` 原本用「前 10 條 band 合計」當全邊總量（牛 4,381／熊 3,135），
  但 `mainData` 每邊最多 10 條，只覆蓋 37%–81%。改用 `furtherData.sumBull[0]`／`sumBear[0]`
  （即 `cbbc_street.history.bull[-1]`）：12-11 熊證「1.5% 內」由 13.1% 回到真值 4.8%
  （精確 358 張 = 4.2%）。
- **修 bug②現貨價**：表格用 `hsi_cash.last`（22,227），文字點數距離卻由 22,178 反推。
  現改為 `spot` 只取一次，百分比與點數同源，並在表頭印出 spot 本值。
- **表體改版**：由 2 行快照（最近收回價／距離／1%／1.5%／全遊）改為 **5 行累計掃蕩表**
  （0.5／1／1.5／2／3% × 約幾點 × 向下／向上掃到 × 兩邊累計張數）。累計＝門檻內全部，
  前後行相減即該段新增；`約點數`欄由現貨乘百分比得出，與觸發位可互算。
- **結論分層**：`_readings()` 固定輸出三行——近場 0–1.5%／第二圈 1.5–2%／全邊存量，
  各自標明用邊把尺，唔再合成「上方料厚得多」或「下行殺牛風險較大」單句。
- **新 `briefing/cbbc_ladder.py`**：抓港交所 `CBBC{MM}.zip`（UTF-16 + tab），
  只留 HSI，份數 ÷ 換股比率 ÷ 50 = 期指張數，再按「牛證收回價 < 當日最低／熊證 > 當日最高」
  剔除當日日內已被收回的死證（高低點取騰訊 hkHSI 日線）。跨月自動抓上一個月包。
  接上後 1.5% 門檻由「按格攤分 342」變「精確 358」，5%／8% 掃蕩成本亦計得出
  （band 只有 ±2% 覆蓋）。
- **`main.py` 自動注入**：採集完即 `_attach_cbbc_ladder(data)`，寫入
  `data["cbbc_street"]["ladder"]`；失敗只 warn，模組自動退回分箱口徑，不阻斷發稿。
  **v5.30.1 補強（同日發現恒生 band 整站回 391 bytes HTML）**：唔再因為 band 死就跳過——
  有 ladder 就直接重建整個 street dict（100 點檔位、重貨帶、六日趨勢由同一份月包計出，
  六日總量與恒生 sumBull/sumBear 對得上：12-04 6,594／8,600、12-11 5,374.5／8,541.1）。
  即一條源死唔會令整個牛熊模組消失。港交所 `_get` 加 3 次退避重試（實測偶發 TLS reset）。
- **Discord 帶 md 表**：`analysis(data, as_txt=True, md_table=True)` 把表格放進 ``` 圍欄
  （Discord 唔渲染表格語法，code block 用等寬字）；欄位按 East-Asian 寬度補齊，手機上一樣對得齊。
  `notify.send_discord` 加 `_fit_extra()`：總長超 2000 時先削前面文字、**優先保住表格**，
  headline 與 md/html 連接一定保留。
- **口徑自檢**：`_checks()` 驗分母覆蓋率、累計單調性、佔比合計、最近收回價是否在現價正確一側；
  任何一條不過就在輸出尾附「口徑自檢」警告。
- **prompt 模組 6 加約束**：正文唔准混合兩把尺（近場占比 vs 最重倉帶距離），
  佔比分母用全邊總量。
- 測試：`tests/test_render.py` 對應改寫（累計表欄名、圍欄、ladder 口徑、空字串）；
  `tests/run_all.py` 四套件全綠。

### v5.32（2026-12-24 第十二輪）：結構由程式强制／ADR 口徑／CCASS 口徑／Discord md 表

**背景**：12-24 線上簡報（`groq · qwen3.8-27b`）同本地管道對唔上，用戶點出 7 個問題。
根因唔係數據錯，而係**模型完全冇跟 guide 嘅模組結構**，加上 digest 漏欄位：

- **① 結構漂移（問題 1／3／4／5）**：模型自創「1 隔夜美股…2 期貨與基差…5 技術面與資金流向…7 風險提示與觀察」，
  而且在「今日開盤總判斷」後**另起 `# 港股盤前市場簡報` 重寫第二份**（1-7＋觀察清單再講一次）。
  日誌有 `输出校验：缺少模块 夜期與期指`，證明 guide 要嘅模組同模型寫嘅兩套。
- **② 重複段成因**：`main.py` 補全續寫把完整 user prompt 再丟一次，模型索性重寫整份
  （`validation.notes`：補回 3832 字）。今次改成**只叫缺節、只准 `## N. 標題`、禁 H1、禁重寫**。
- **③ ADR 結論錯（問題 2）**：`data.json` 實測 網易 **+1.95%**、阿里 +0.56、京東 +0.41、百度 −0.48，
  多數係升；模型寫「百度、網易跌幅較大」，引用嘅 −1.28／−1.59／−1.42 其實係 **`discount_pct`（折溢價）**。
  根因：`build_slim_user_prompt` 的 digest 只給 `[[name, discount_pct]]`，**整欄漏掉 ADR 漲跌幅**。
- **④ 代碼配錯名（問題 6）**：slim digest 的 `ccass` 只有 `{code: [delta, delta_pct]}`、冇中文名，
  `HK_CORE` 亦缺 02800／07300 → 模型自己配（00941→京東、02800→恒生科技 ETF）。
- **⑤ −53.242% 係真數但口徑錯（問題 7）**：該數字係 **A00003（中國結算滬）單一參與者**
  286,325,000→133,880,500 股嘅**自身變動%**（佔總持股僅 2.45%）；
  02800 **全體參與者合計**淨變動係 **−37,190,107 股（−0.731%）**。

改動：
- **新 `briefing/outline.py`（核心）**：模型輸出只當**素材**。按關鍵詞切段→歸位到固定 8 段→
  去重（同節只留第一份有內容）→重新編號→丟已取消章節→校正「名稱（代碼）」。
  只有 `##`（level 2）可以做段界（程式注入嘅 `### 期貨/夜期影響`、`### 牛熊證街貨結構` 唔准搶段）。
- **新模組順序（用戶指定，期權置首）**：1 期權與大戶持倉｜2 隔夜美股盤後分析｜3 夜期與期指｜
  4 港股 ADR 表現｜5 宏觀利率與匯率｜6 資金流向與持倉結構｜7 牛熊證街貨分布分析｜8 風險提示。
  **取消**：技術面與資金流向、今日重點觀察清單、開盤預測總結、港股今日焦點。
- **`render.py` 按標題插表**（原本按模組編號——牛熊表就係咁插錯入「期權」節）：期權／美股／夜期／
  ADR／資金流／牛熊各插自己嗰節；只認 `##` 標題。模組缺節但有表 → 程式補一節，數據唔會靜靜消失。
- **ADR 表加「ADR隔夜漲跌幅」欄**，並在表前由程式先講方向（`程式口徑：7 隻中 4 升 / 1 跌 / 2 平`）；
  OTC 無盤後寫「—（收盤定價，無盤後成交）」，唔再寫成「平盤」。正文若寫「普遍下跌」但表多數係升，
  頭部自動出 **⚠️ ADR 方向校驗**。
- **CCASS 表加「股票層全體參與者合計淨變動」小表**，明細欄改「**該參與者變動%**」＋「佔CCASS總持股」%，
  並寫明「−53% 係席位自己嘅變動，唔係整隻股票淨流出」。
- **slim digest 補欄位**：`adr` 改 `[name, pct, discount_pct]`、`ccass` 加 `n`（中文名）同 `net`（合計淨變動、佔上期%）；
  `HK_CORE` 補 02800 盈富基金／07300 南方一倍放空恒生指數。
- **Discord**：新增 `notify.table_md_embeds()` —— ADR 漲跌／CCASS 股票層淨變動兩張 **md 表**用 embed 一齊發
  （content 2000 字上限唔會被表擠走 headline 同連結）；`_SECTIONS` 同步新 8 段；冇內容嘅節唔再出「本期無此部分內容」佔位。
- 測試：`tests/test_render.py`、`tests/test_offline.py` 對應新 8 段改寫（模組數、嵌入位置、ADR/CCASS 口徑、
  Discord 分段上限），`run_all` 四套件全綠。

### v5.33（2026-12-24 第十三輪）：數字對賬閘／名稱唔准猜

**背景**：v5.32 之後仍有兩類「模型自編」風險——① 正文數字（例如「升 1.5% 掃 410 張熊證（13.1%）」）
喺程式表同數據都搵唔到（真值 548 張／6.3%），之前只靠 prompt 口頭約束，冇任何機器檢查；
② 數據只有代碼、冇中文名時，模型會憑記憶配名（941→京東、2800→科技指數 ETF）。

改動：
- **新 `briefing/audit.py`（數字對賬閘）**：
  - 通用池＝**slim digest**（真正餵給模型的壓縮版）＋程式表＋牛熊分析＋簡報必引用的子樹
    （derived／futures／沽空／南向／CCASS 差分／ADR／OI 日線等），實測約 2,000 個值。
    曾用完整 `build_user_prompt` 做池 → 池漲到 1.2 萬個數，容差 1% 之下「777 點」撞「775 點」，閘直接失效，故不採用。
  - **張數池獨立**：牛熊／期權持倉／期貨 OI 的張數單獨成池，「410 張」呢類整數唔會借用 ADR／CCASS 的同值過關。
  - 只審**散文**（`strip_tables` 剔除圍欄、`|` 表行、`>` 與 `<!--` 行）；排除 <=10 細整數、1900-2100 年份、
    4-5 位無千分位整數與前導 0 的代碼（00981）、固定階梯百分比（0.5/1/1.5/2/3/5…）。
  - 命中唔到 → 寫 `validation["number_audit"]`（最多 8 條，含原文、單位、上下文），
    `render.header_warning()` 在簡報頭出「⚠️ 數字對賬」，`notify` 同步推一個 Discord 欄位。
  - 實測：12-24 事故句全部捉到（410 張／13.1%／777 點），真實牛熊／ADR／CCASS 句子 0 誤報。
- **名稱閘擴展（`outline.fix_name_code`）**：代碼在 `HK_CORE`／`ADR_MAP` 手冊 → 換成手冊名；
  手冊冇此代碼 → **刪名只留代碼**（唔再加括號補名），並記低「手冊無此名」。
- **`prompt.py`**：第 8 條加「數據只有代碼、冇中文名 → 就只寫代碼」；新增第 9 條【數字對賬】
  （每個數字要能在輸入數據／程式表找到，自己推算要標「推算」，寧願唔寫數字）。
- 測試：`tests/test_offline.py` 新增 audit 與名稱閘斷言（池、事故句、表內數不審、代碼不當數字、
  階梯百分比、張數池獨立、名稱三態），`run_all` 四套件全綠。

### v5.34（2026-12-24 第十四輪）：牛熊證排第一／說法對賬閘／假缺模組修復

**背景**：用戶上傳線上 12-24 一輪真實輸出（briefing-51526500436.zip）做自查，發現 v5.33 閘只管「數字」，
不管「說法」，於是仍然出街六類錯，而且第一錯就係**表同文字互相打臉**：

1. 牛熊段（原第 7）程式表有完整累計掃蕩（0.5%→3%、約點數、累計掃牛／熊），正文寫「牛熊證街貨數據暫缺，無法評估」；
2. 期權段程式表有「參與者持倉合計」（Top10 長 154,264／短 151,448 張），正文寫「數據暫缺具體大戶持倉變動細節」；
3. 夜期段程式表 22,772.40（+0.67%）、基差 **+74.99（升水）**，正文寫「夜期收報 21,850 點，跌 120 點」「期指貼水 35 點」——
   點位、方向、升貼水三樣全反（模型用舊記憶敘事）；
4. 資金流段南向 5 日實際 2 日流入，正文寫「連續五日淨流出」；
5. 宏觀段 DXY 程式 106.37，正文「收報 104.50」自編（數字閘已捉到，但 21,850 因容差 0.5% 漏檢）；
6. health.json 仍報 `missing_modules: ['夜期與期指','資金流向與持倉結構']`，而兩節都有內容 →
   頭部出「輸出校驗：缺少模組」自我矛盾。根因：`main.check_output_modules` 用 `all(k in content)`，
   把「任一命中即可」的同義關鍵詞當「必須全部出現」（夜期要同時有「夜期」「期指」「基差」）→ 永遠報缺。

改動：
- **出街順序（`briefing/outline.py`）**：`ORDER` 改為 cbbc → opt → us → night → adr → macro → flow → risk，
  **牛熊證街貨分布分析排第一**（用戶要求）。`notify._SECTIONS` 同步，Discord embed 同序。
- **新「說法對賬」`audit.claims(content, data)`**（與數字閘互補，寫 `validation["claim_audit"]`）：
  - ① 有程式表卻寫「數據暫缺／無法評估」→ 標記（自動排除個別標的缺料，如「拼多多數據暫缺」不誤報）；
  - ② 基差講反：程式升水、正文寫貼水（或反之）→ 標記；
  - ③ 南向「連續 N 日」與最近 5 個已結算交易日的流入／流出日數相反 → 標記。
- **數字閘容差收緊（`audit._tol`）**：點位 `max(1, 0.05%)`、張數 `max(1, 0.2%)`、其他 `max(0.05, 0.3%)`。
  原本 0.5% 容差令「21,850 vs 22,772」（差 922 點、4%）竟然過關；收緊後 12-24 三個錯數字全部命中。
- **假缺修復（`main.check_output_modules`）**：改用 `outline.missing(content)` 逐節判定（標題在＋本節有實質內容即算有），
  `health.missing_modules` 不再無中生有。
- **南向事實句（`render._south_fact_line`）**：在資金流節插入程式口徑一行——
  「最近 5 個已結算交易日（X→Y）N 日淨流入／M 日淨流出，合計 ±Z 億；最新連續 K 日淨流出」，
  模型即使講錯，讀者也有可核對的基準句。
- **`briefing/prompt.py`**：模組說明按新順序重排，並加四條硬規則——
  「表有數就唔准寫數據暫缺」（牛熊）、「參與者持倉合計表就係大戶持倉變動」（期權）、
  「夜期唔准自報期指點位／基差點數／升跌點數百分比，一律照抄程式表」（附 12-24 事故原值）、
  「DXY 只可照抄 `rates_assets.dxy.last`」「南向方向只可用程式事實句，唔准寫『連續』除非程式講連續」。
- **`notify.py`**：新增「⚠️ 說法對賬（N 處同數據相反）」embed 欄位。
- **`render.header_warning`**：可同時出「數字對賬」＋「說法對賬」兩行。
- 測試：`tests/test_offline.py` 新增 11 條（順序、歸位後第 1 節係牛熊、`outline.missing` 逐節判、
  有表講暫缺命中、拼多多不誤報、貼水講反命中、連續五日命中、正常敘述不誤報、claim_audit 寫入、
  header 兩段、ORDER 8 節）。**12-24 真數據回放**：8 段順序正確、牛熊累計表在第 1 節、
  missing 為空、6 條說法矛盾全中、南向事實句輸出「2 日淨流入 / 3 日淨流出，合計 -123.94 億；最新連續 2 日淨流出」。
  `run_all` 四套件全綠。

## 十五、免責聲明
市场数据来自第三方公开接口，简报内容由大模型自动生成，仅供研究参考，**不构成任何投资建议**。
