# 最终固定模板（GitHub 自动执行版）

```text
📊 A股板块轮动简报｜{report_date}
🗂 数据来源：{data_source}

🧭 一句话总结：
{headline}

💸 北向资金（成交额口径）
{northbound_flow}

🏷 北向持股变化前五（1日，按增持比排序）
{day_stock_rows}

📅 北向持股变化前五（5日，按增持比排序）（截至 {latest_date}）
{five_day_stock_rows}

🛡 国家队持仓（{as_of}，前8）
{national_rows}

🧱 核心板块（相对 沪深300ETF 超额）
板块    代码   当日   短期 中期 动作
{core_rows}

🎯 主题板块
主题   代码   当日   短期 中期 动作
{theme_rows}

🔁 连续性
板块   连涨
{streak_rows}

📝 交易解读：
{interpretation}

⚠️ 风险提示：
本简报只反映板块相对表现与资金轮动迹象，不构成投资建议。
```