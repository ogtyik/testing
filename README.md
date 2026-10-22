# 每日港股盘前简报（GitHub Actions 版）

把原本在豆包内定时执行的「每日港股盘前简报」任务，移植为可在 **GitHub 上部署、由 GitHub Actions 定时运行** 的项目。

- **触发时间**：工作日（周一至周五）北京时间 **08:30**，港股开盘前
- **生成模型**：NVIDIA NIM `nvidia/nemotron-3-ultra-550b-a55b`（OpenAI 兼容接口，开启思考链）
- **语言**：简报全文（正文 / 图表 / 界面文案）為**繁體中文**
- **产物**：`output/<日期>/briefing.md`（正文）、`briefing.html`（含 ECharts 图表）、`reasoning.md`（模型思考过程）

---

## 一、效果

每天 08:30 自动生成 11 个模块的盘前简报：

1. 隔夜美股盘后分析（道指/标普/纳指、板块、权重股）
2. 宏观与资产（2Y/10Y 美债、DXY、原油、黄金、VIX）
3. ADR 盘前折价（腾讯/阿里/美团/京东/百度/网易 折算价与折溢价）
4. 夜期与期指（恒指期货、期现基差）
5. 南向资金（当日净流入 + 跨天连续趋势）
6. 权重板块速览
7. 港股今日焦点（亚太市场、A 股）
8. CCASS 核心权重持仓变动（精简版，best-effort）
9. 牛熊证街货分布（best-effort）
10. 关键支持/阻力位
11. 开盘预测总结 + 今日重点观察清单

简报正文结论前置；HTML 附 ECharts 图表：**牛熊街货双向条形图**（牛证蓝 `#2563EB`、熊证红 `#DC2626`、收回价高→低、现货居中标注）与**恒指/恒生科技近 8 日走势**图。

## 二、部署到 GitHub（5 分钟）

1. **把本目录推送到你的 GitHub 仓库**（新建仓库或 fork 后推送）。
2. **配置 Secret**：仓库 → `Settings` → `Secrets and variables` → `Actions` → `New repository secret`
   - Name：`NVIDIA_API_KEY`
   - Value：你的 NVIDIA API Key（[build.nvidia.com](https://build.nvidia.com) 获取）
   - （可选）Name：`DISCORD_WEBHOOK_URL`，Value：Discord 频道 Webhook URL（用于自动推送简报，见下方「五、Discord 推送」）
3. **启用 Actions**：仓库 → `Actions` 页确认 workflow 已列出（首次推送后自动出现）。
4. **验证**：Actions 页 → 选中 `Daily HK-US Stock Briefing` → `Run workflow` 手动触发一次；成功后 `output/<日期>/briefing.md` 会被提交回仓库，并在 `Actions` 运行日志中打印摘要。

> 定时触发已内置（`30 0 * * 1-5` UTC = 08:30 北京时间），无需额外配置。
> 若希望每天多份或指定香港假期跳过，见下方「自定义」。

## 三、本地运行（测试/调试）

```bash
pip install -r requirements.txt
# 复制 .env.example 为 .env，填入 NVIDIA_API_KEY
python main.py
# 指定日期回测：
# BRIEFING_DATE=2026-10-20 python main.py
```

产物生成到 `output/<日期>/`。`briefing.html` 直接浏览器打开即可（图表需联网加载 ECharts CDN）。

## 四、数据源（全部免 API Key）

| 模块 | 主源 | 备用 | 说明 |
|---|---|---|---|
| 美股指数/板块/权重股 | 新浪财经 `hq.sinajs.cn` | — | 已验证 |
| 港股/ADR/汇率 | 新浪财经 `rt_hk*` / `gb_*` / `fx_*` | — | ADR 折算比见 `briefing/config.py`，拆股后需复核 |
| 恒指期货（夜期） | 新浪 `hf_HSI` | yfinance `HSI=F` | OI 无免费源，简报注明暂缺 |
| 2Y/10Y 美债 | FRED `fredgraph.csv`（重试×3） | yfinance `^TNX`/`^FVX`/`^IRX` | runner 上 FRED 偶发超时，失败自动切 yfinance（2Y 无对应符号时暂缺） |
| VIX / DXY / 亚太指数 | yfinance | 新浪 | — |
| A 股指数（上证/深证/创业板） | 新浪 `sh000001` 等 | — | 字段与港股 rt_hk 不同，走独立 `parse_a_share`（现价/昨收/涨跌幅正确） |
| 汇率（USDHKD 等，ADR 折算用） | 新浪 `fx_*` | — | 取中间价 f[8]（非买价），避免 ADR 折溢價系统性偏差 |
| 南向资金 | 东方财富 `kamt/get` | — | 万元口径换算为亿元；休市占位值（净流入=当日额度）自动识别为暂缺 |
| 恒指/恒生科技历史序列 | 腾讯财经 `fqkline/get`（hkHSI / hkHSTECH） | yfinance `^HSI` | Yahoo 无 `^HSTECH` 符号，恒生科技改走腾讯接口 |
| CCASS 持仓 | 港交所 CCASS 搜索表单 | — | 标准 ASP.NET 流程（`__EVENTTARGET=btnSearch`）；总超时 120s 提前结束并标记 `partial`；部分网络环境会被拦截，失败自动降级 |
| 牛熊街货分布 | 恒生银行牛熊证超级市场 `cbbcBandChart` JSON 接口 | — | 与豆包原定时任务同源（相对期指张数口径）；港交所每日 xls 实测全 404，已弃用 |

> 数据源均为免费公开接口，未配置任何第三方 Key；部分接口对**数据中心 IP（含 GitHub Runner）**存在限流/拦截可能，脚本已做多级降级，不会中断整份简报。

## 五、自定义

### 1. 简报内容
- 覆盖股票 / ADR 折算比：编辑 `briefing/config.py` 中的 `HK_CORE`、`ADR_MAP`、`US_MEGACAP`、`CCASS_WATCH`
- 提示词与模块结构：编辑 `briefing/prompt.py`
- 图表配色：`briefing/config.py` 的 `CHART_STYLE`（保持牛蓝/熊红约定）

### 2. 触发时间
- 修改 `.github/workflows/daily-briefing.yml` 中 `schedule.cron`（注意：GitHub cron 为 **UTC**，北京时间 08:30 = `30 0 * * 1-5`）

### 3. 模型参数
- `.env.example` / workflow env：`NVIDIA_BASE_URL`、`NVIDIA_MODEL`、温度/采样由 `briefing/config.py` 控制
- **温度**：默认 `0.3 / top_p 0.85`（金融简报求稳定可复现；若想恢复多样化的 1.0/0.95，改 `config.py` 两个常量即可）

## 五、Discord 自动推送

配置了 `DISCORD_WEBHOOK_URL` 后，每次简报生成完毕会自动推送到 Discord 频道：**一條消息 = 文字版 Embed（四大欄位）+ `briefing.md` 附件**（按用户要求只发 Markdown 附件，不发 `briefing.html` / `reasoning.md`）。

**Embed 四大欄位**（自动从简报正文提取，控制长度：每欄位 ≤1000 字符、合計 ≤5000，遠低於 Discord 限制，不發送構建日誌）：
1. **開盤總判斷** — 開篇結論（如無標題段落則取正文開頭）
2. **開盤預測總結** — 「11. 開盤預測總結」章節
3. **隔夜美股盤後分析** — 「1. 隔夜美股盤後分析」章節
4. **宏觀與資產** — 「2. 宏觀與資產」章節

**创建 Webhook（1 分钟）：**
1. Discord 桌面/网页端 → 进入目标频道 → 齿轮图标「编辑频道」
2. 「集成」→「Webhook」→「新建 Webhook」→ 给机器人起名（如 `港股盘前简报`）
3. 复制 Webhook URL，填入：
   - GitHub：仓库 `Settings → Secrets and variables → Actions` 新建 secret，Name `DISCORD_WEBHOOK_URL`，Value 粘贴 URL
   - 本地：`.env` 中 `DISCORD_WEBHOOK_URL=你的URL`
4. 留空/不配置则自动跳过推送，不影响简报生成

> 注意：Webhook URL 相当于频道写入权限，请勿公开分享。更换/失效后只需更新 secret 并重新触发一次 workflow。

**失败告警**：任务生成失败时（如 LLM 接口持续不可用），会自动向同一 Discord 频道发送一条纯文本告警（不发长日志）；workflow 层面 `if: failure()` 也有一层兜底通知。

## 六、已知限制

- **CCASS**：免费接口不稳定（标准 ASP.NET 表单流程），脚本会降级并在简报头部注明「数据暂缺」，不阻断其他模块。
- **新闻/财报事件**：未接入新闻 API，模块 7 的事件面基于权重股与板块强弱推断，并标注为「推测」。
- **节假日**：`last_trading_date` 优先用腾讯恒指日 K 的最后日期反推真实交易日（自动覆盖香港公众假期）；K 线拉取失败时退回周末跳过逻辑。休市日运行仍会照常生成，数据为上一真实交易日。
- **思考链**：nemotron 思考过程较长，单次运行（含采集）通常 1~4 分钟；LLM 网络抖动/429 会自动退避重试（2s→6s），Actions 超时上限 30 分钟。

## 七、目录结构

```
├── .github/workflows/daily-briefing.yml   # 定时任务（08:30 工作日）
├── main.py                                # 入口
├── briefing/
│   ├── config.py                          # 行情代码 / ADR 折算 / 图表风格 / Discord
│   ├── sources.py                         # 数据采集（新浪/FRED/东财/腾讯K线/CCASS）
│   ├── llm.py                             # NVIDIA nemotron 客户端（流式+思考链）
│   ├── prompt.py                          # 11 模块提示词
│   ├── notify.py                          # Discord Webhook 推送
│   └── render.py                          # Markdown + ECharts HTML
├── output/<日期>/briefing.md|html         # 每日产物（随仓库提交）
├── state/state.json                       # 南向资金历史（跨天趋势）
├── requirements.txt
└── .env.example
```

## 八、测试

解析函数单元测试（A 股/外汇/期货/美股/港股字段映射，防字段错位回归）：

```bash
python tests/test_parsers.py
```

## 九、免责声明

本项目的市场数据来自第三方公开接口，简报内容由大模型自动生成，仅供研究参考，**不构成任何投资建议**。
