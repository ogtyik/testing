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
| 牛熊檔位街貨的按日歷史（v4.2，輔助層） | 恒生 `cbbcBandChart?sdate=<日期>` 逐日回看（`CBBC_BAND_DAYS=20`） | — | 取回后缓存进 `state["cbbc_bands"]`（只留最近 60 天），之后每天只补新增那一天；用於「優先攻擊方向」嘅命中率统计，as_of 严格早于当日 → 无前视 |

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
- **仓库体积（v4.1 起请注意，v4.2 又涨了一档）**：`hsi_history.HSI_LONG/HSTECH_LONG`（各 900 根）+ `hsi_30m.bars`（约 767 根 30m ≈ 120KB）+ `cbbc_bands_hist.by_date`（60 天档位快照 ≈ 15KB）会让每期 `data.json` 从约 230KB 涨到 **≈550KB**；workflow 保留 20 个交易日产物，仓库每日约 +550KB。想瘦身：`SYSTEMS_HIST_BARS=400`（日線走前式样本缩到约 130 个交易日）、`HSI30_ON=0`（关 30m 层，省 135KB/期）、或把 workflow 的保留数从 20 降到 10。**不要把 HSI_LONG / hsi_30m 从 data.json 手工删掉**——删了 `--from-data` 复跑就只剩短序列，五系統与 30m 的胜率统计都不再可复现。
- **思考链**：单次运行（含采集）通常 1~4 分钟；Actions 超时上限 30 分钟。

## 八·2、牛熊證數據源：現源、時效、同點解唔換 UBS（用戶 2026-11-20 问）

- **现源**：`https://www.cbbc.hangseng.com/zh-cn/data/cbbcBandChart?ucode=HSI&step=10&spread=100&sdate=<日期>`（恒生銀行「認股證及牛熊證超級市場」，資訊由財經智珠網／港交所資訊服務提供）。**全市場口徑**（所有發行商合併），正係模块 9 同「散戶反指」第一票要嘅嘢。
- **時效（實測 2026-11-20 03:00）**：要求 `sdate=2026-11-20` → 返回 `sdate=2026-11-19`，`udates=[11-19,11-18,11-17,11-16,11-13,11-12]`。即係**收市後更新嘅 T-1 結算值，唔係即時**。對 08:30 盘前触发而言，呢個已經係全世界都攞唔到更早嘅值（港交所自己嘅每日街貨報告同樣 T+1）。代码里 `street_stale` 会标「连续两期 as_of 相同＝未更新」。
- **单位地雷（v4.1 已改标）**：`d1..d6`、`sumBull/sumBear` 都係「**相對期指張數**」（按恒指期貨合約歸一），唔係牛熊證實際張數。旧版图上/正文写「878 張」会误导，现在图上、正文提示、prompt 写法三处都强制写「相對期指張數」。
- **为什么不换 UBS**：① **口径变窄**——UBS 係其中一個發行商，佢公布嘅街貨只覆盖 UBS 自己发行嘅产品，换过去模块 9 同反指第一票就从「全市场拥挤度」变成「单一行嘅货底」，六日趋势与占比全部要重新解释；② **技术不稳**——本机实测三个入口全部不通：`wss.ubs.com` DNS 解析失败、`research.ubs.com` 连接失败、`www.ubs.com/hk/tc/derivative_warrants/cbbc.html` 回 **403（Akamai 挡）**，喺 Runner 上靠 scrape 网页会日日断；③ **时效没有改善**——UBS 街货统计同样收市后更新，不会比 T-1 更新。
- **如果将来要加**，有意义嘅係**加多一层发行商维度**（UBS/法興自己嘅上市與收回數據，當「邊個發行商嘅證被殺得多」嘅旁證），或者用港交所官方每日報告做互证（本仓已实测 HKEX 每日 xls 404，本机连 hkex.com.hk 都 DNS 不通）——而唔係替换走恒生。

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

新增兩個工具（`scripts/`，快取寫 `backtest_data/`，已加入 `.gitignore`）：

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

## 十二、免責聲明
市场数据来自第三方公开接口，简报内容由大模型自动生成，仅供研究参考，**不构成任何投资建议**。
