# A股板块轮动简报｜GitHub 自动执行模板

港股板块轮动模板（`hk-sector-rotation`）的 A 股適配版。可直接上传到 GitHub：

- 在 GitHub Actions 自动生成手机版 A股板块轮动简报（文字版）
- 在 GitHub Actions 生成**单页互动 HTML 报告**（深色终端风，与港股/美股版同一套视覺），
  并推送到另一个开了 GitHub Pages 的仓库
- 支援手动执行（`workflow_dispatch`；如需自动排程见下文「内建 GitHub Actions 行为」）
- 数据全部来自免费接口（东方财富行情/北向/持股/F10 ＋ akshare），可选发送到 Discord Webhook
- 自动保存 `brief.txt` / `live_input.json` / HTML 报告为 GitHub Actions artifact

## 目录

- `.github/workflows/run-brief.yml`：文字版简报工作流
- `.github/workflows/run-rotation-html.yml`：HTML 报告工作流（生成＋推 Pages 仓）
- `scripts/build_market_data.py`：抓取 A股数据并生成 `live_input.json`
- `scripts/render_brief.py`：根据 JSON 资料生成文字简报
- `scripts/post_to_discord.py`：可选的 Discord webhook 发送器
- `scripts/cn_kline.py`：A股日K抓取降级链（共享模块）
- `scripts/build_etf_universe.py`：ETF 股票池构建器（月更，各板块 ETF 前10大持股去重）
- `scripts/momentum_scanner.py`：动量排名扫描器（股票池→排名＋个股K线）
- `scripts/build_broad_etf.py`：宽基ETF护盘雷达（上交所份额×不复权收盘价→净申购→护盘/赎回信号）
- `config/sectors.json`：基准＋核心/主题板块 ETF 配置＋国家队监控清单（单一数据源）
- `data/universe/momentum_universe.csv`：动量股票池（committed 后备池，约 147 档；月更重建产物同格式覆盖）
- `data/universe/etf_sector_map.json`：股票→多重板块标签映射（月更产物，报告筛选用；构建失败时用后备）
- `rotation-html/build_report.py`：HTML 报告产生器（读 live_input.json＋补抓日K）
- `rotation-html/template.html`：HTML 报告模板（深色终端风）
- `data/sample_input.json`：示例输入资料（离线测试用）
- `docs/data-sources.md`：数据口径与来源笔记（北向/国家队查证结果）
- `docs/status-glossary.md`：状态词库规格
- `docs/template.md`：最终固定模板

## A股 vs 港股版的关键差异

1. **板块全部用 ETF**：港股版核心/主题用「4 股篮子」；A股版直接用各板块代表 ETF
   （核心 11 只＋主题 16 只，代码已逐一经东方财富行情接口验证，见 `config/sectors.json`）。
   基准＝`510300`（沪深300ETF），涨幅口径＝相对基准超额。
2. **北向资金口径改变**：2024-08-19 起沪深港通每日**净买额停止披露**
   （东方财富 `NET_DEAL_AMT=null`，已实测确认）。本项目改用：
   - **成交额**（`DEAL_AMT`，单位千万元→亿）：当日/5日/20日＋较前期放量/缩量
   - **个股持股增减**（`RPT_MUTUAL_STOCK_NORTHSTA`，akshare 同源）：
     1日/5日持股市值变化前五（增持比排序）＝北向加减仓雷达
3. **国家队板块（已按用户要求移除报告展示）**：数据层代码仍在 `build_market_data.py`
   （东方财富 F10 十大流通股东，季报口径），但 workflow 默认 `--no-national` 跳过，
   HTML 报告不再显示国家队持仓/加减仓区。想恢复：去掉 workflow 的 `--no-national`
   并在 `rotation-html/template.html` 恢复 `sec-national` 区块。
4. **K线来源降级链**：东方财富 push2his（主源，fqt=1 前复权）→ yfinance（.SS/.SZ）
   → Yahoo v8 chart API。港股版系 yfinance 主源；A股东方财富更稳，故换序。
5. **动量股票池（月更＋去重，与港股版同机制）**：`scripts/build_etf_universe.py`
   读 `config/sectors.json` 的 27 只板块 ETF，由东方财富 fundf10 抓各 ETF **最新一期前 10 大持股**
   （季报披露口径），跨 ETF **去重**（跨板块股票保留多重板块标签→`etf_sector_map.json`）后覆盖
   `data/universe/momentum_universe.csv`。workflow 用 `--if-stale-days 25` 控制月更频率；
   构建失败（或池档案太新）自动降级用 **committed 后备池**（约 147 档大中盘，已入 repo）。
   想扩池：改 config 加 ETF，或直接改后备 CSV。

## 你需要设置的 Secrets / Variables

到 GitHub Repo → `Settings` → `Secrets and variables` → `Actions`：

| 类型 | 名称 | 用途 |
|---|---|---|
| secret | `PAGES_DEPLOY_PAT` | 对 Pages 仓有 push 权限的 PAT（classic 需 `repo` scope） |
| variable | `PAGES_REPO` | Pages 仓，格式 `owner/repo` |
| secret | `DISCORD_WEBHOOK_URL`（可选） | 推送总结 embed＋Pages 根地址纯文字链接 |

Pages 仓设定：Settings → Pages → Source 拣「Deploy from a branch」→ Branch 拣 `main` / `(root)`。
`site/index.html` 直接就是最新报告；`site/rotation/` 保留当日存档；`site/north_stock_top5/`
保留北向持股快照（append-only）。如在源仓根放 `CNAME` 文件，推送时会自动带入 `site/`，
Pages 仓被 force-push 覆蓋都不会冲走自订域名。

## 本地测试

```bash
python -m pip install -r requirements.txt
# 离线（不连数据源）：用示例数据验证 HTML／简报生成
python rotation-html/build_report.py --input data/sample_input.json --no-candles --summary-out output/rotation-summary.txt
python scripts/render_brief.py --input data/sample_input.json --output output/brief.txt
python tests/test_all.py          # 29 个离线单元测试，不打网络
# 线上（需能连东方财富/akshare/上交所）
python scripts/build_market_data.py --output data/live_input.json
python scripts/build_etf_universe.py --force   # 月更股票池（27 只 ETF 前10大持股去重）
python scripts/build_broad_etf.py --output output/broad_etf.json   # 宽基ETF护盘雷达数据
python rotation-html/build_report.py --input data/live_input.json --broad output/broad_etf.json --summary-out output/rotation-summary.txt
python scripts/momentum_scanner.py --universe data/universe/momentum_universe.csv --benchmark 510300 --output output/momentum_rank_output.json
```

`build_market_data.py` 除错开关：`--no-national`（跳过国家队扫描）、`--no-north-leaders`（跳过北向持股前五）。
`run-rotation-html.yml` 提供 `no_candles` / `skip_momentum` / `mode`（auto/daily/weekly/both）inputs。

## 内建 GitHub Actions 行为

- 事件：两条 workflow 都只有 `workflow_dispatch`（手动执行）
- Run CN Brief：装依赖 → `build_market_data.py` → `render_brief.py` → 上传 artifact → 可选发 Discord
- Run CN Rotation HTML：装依赖 → 解析 mode（周六/日→both，用 Asia/Shanghai 时区）→
  K线快取 → `build_market_data.py` → ETF 股票池月更（旧过 25 日才重建，失败降级 committed 池）→
  动量扫描（失败只没动量区，不报红）→ 宽基ETF护盘数据（失败只没护盘雷达区，不报红）→
  `build_report.py` 生成 HTML＋summary → 准备 `site/` → 上传 artifact →
  append-only 推送 Pages 仓 → 可选发 Discord（总结 embed＋根地址链接）→ 失败告警
- 数据过旧（长假期）只在页脚标示「数据可能过旧」，不会令 workflow 报红
  （A股最长自然休市约 9-10 个日历日，stale threshold 设 12 日）

> 如需自动排程：在 workflow 的 `on:` 加 `schedule: - cron: "40 7 * * 1-5"`（UTC 07:40＝A股 15:40，
> 收市后），或用外部 cronjob 打 `workflow_dispatch` API。GitHub 自己的 schedule 在高峰时段会延迟甚至跳过。

## 目前覆蓋範圍

### 基准
- `510300` 沪深300ETF（华泰柏瑞）

### 核心板块（11个；各 1 只代表 ETF）
- 银行 `512800` · 券商 `512880` · 证券保险 `512070` · 医药 `512010` · 医疗 `512170`
- 消费 `159928` · 地产 `512200` · 军工 `512660` · 煤炭 `515220` · 有色 `512400` · 汽车 `515030`

### 主题板块（16个；各 1 只代表 ETF）
- 人工智能 `515070` · 半导体 `512480` · 计算机 `512720` · 通信 `515880` · 机器人 `562500`
- 游戏 `159869` · 传媒 `512980` · 创新药 `159992` · 白酒 `512690` · 光伏 `515790`
- 新能源 `516160` · 黄金 `518880` · 红利 `510880` · 农业 `159825` · 稀土 `516780` · 家电 `159996`

### 北向资金
- 来源：东方财富 `RPT_MUTUAL_DEAL_HISTORY`（MUTUAL_TYPE=005）
- 输出：`当日成交额 / 5日成交额 / 20日成交额`＋方向（较前期放量/缩量/持平）
- 注意：**净买额已停披露**，不要当净流量用；每日成交额长条图供 HTML 报告

### 北向持股加减仓（前五）
- 来源：东方财富 `RPT_MUTUAL_STOCK_NORTHSTA`（akshare `stock_hsgt_hold_stock_em` 同源）
- 门槛：持股占流通比 ≥ 1%（`config/sectors.json` 可改 `hold_ratio_min_pct`）
- 输出：1日/5日持股市值变化前五（按增持比排序）＋持股占比/变化金额；行可点击看个股 K 线

### 国家队持仓＋加减仓（已移除报告展示）
- 按用户要求取消：workflow 默认 `--no-national`（跳过 F10 扫描），HTML 报告不再显示该区
- 数据层代码保留在 `build_market_data.py`（来源：东方财富 F10 十大流通股东，季报口径，
  监控 28 只关键蓝筹的汇金/证金/社保/养老持股与加减仓），需要时可恢复

### 动量排名（可选区）
- 池：`data/universe/momentum_universe.csv`——**月更**（workflow 每次 run 检查 `built_at`，
  旧过 25 日就由 `build_etf_universe.py` 重建：27 只板块 ETF 各取前 10 大持股→去重→覆盖 CSV；
  构建失败降级用 committed 后备池，约 147 档大中盘）
- 多重板块标签：`etf_sector_map.json`（一只股票可同时属于多个板块 ETF，筛选时跨板块匹配）
- 排名口径：20R/60R/120R＝相对 510300 超额报酬的池内百分位；总Rank = 0.5×20R+0.3×60R+0.2×120R
- 三个 tab：超强势（Rank≥85）／贴近250日线／**完整排名＝全部有效股票**（按总Rank 降冪；
  原本前60上限已放开——扫描有效档数即表内档数，K线内嵌仍封顶60档控制 HTML 体积）；点击行展开个股 K 线

### 宽基ETF护盘雷达（可选区）
- 来源：`scripts/build_broad_etf.py`——上交所官方份额接口（`query.sse.com.cn`）× 东方财富不复权日K（fqt=0）
- 标的：8 只沪市宽基 ETF（510300/510310/510330 沪深300、510050 上证50、510500 中证500、512100/560010 中证1000、588000 科创50）
- 净申购＝份额变化 × 当日不复权收盘价；清洗：份额环比 0.72~1.40 之外＝份额折算（置空）、单只单日 >400 亿＝异常（置空）
- **护盘信号**：沪深300 当日跌超 1% 且 8 只合计净申购 ≥ +100 亿（回测：次日超额 +106bp、胜率 69%，有效期约 20 个交易日）→ 横幅＋紫色量柱
- **大额赎回警示**：合计净申购 ≤ -100 亿（回测：60日 -535bp、胜率 22%，赎回侧更稳健）→ 浅蓝量柱
- 图表：8 只 ETF 阴阳烛 tab **单张全宽大图**（按用户要求去掉右侧 60 日长条/信号表），
  成交量附 **20 日均线**（青色）；量柱配色：紫＝护盘、浅蓝＝赎回警示、橙＝平常净申购为正、灰＝平常净申购为负
- 单位口径：`TOT_VOL` 原始单位用 2026-01-21 510300 锚点自检（万份×1 / 亿份×1e4 换算成万份）；
  全窗口净申购峰值 <1 亿时 sanity check 告警（防单位错一个量级令信号永不触发）
- 注意：净申购≠国家队（代理指标）；样本集中于 2024/2026 政策周期，只作定性过滤器，详见 `docs/data-sources.md`

## Discord 发送说明

workflow 内检测到 `DISCORD_WEBHOOK_URL` 就会发：总结 embed＋Pages 根地址纯文字链接；
run 失败时发告警。文字版 workflow 直接发 `brief.txt`。

## 风险提示固定文案

本简报只反映板块相对表现与资金轮动迹象，不构成投资建议。